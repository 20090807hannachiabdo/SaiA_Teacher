import asyncio
import base64
import json
import logging
import secrets
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

from flask import Flask, Response, abort, jsonify, render_template, request
from werkzeug.serving import make_server

from core.agent_workflow import AgentWorkflow
from core.api import ModelBusy
from core.files import ALLOWED_EXTENSIONS, load_file
from core.ielts import is_ielts
from ui.i18n import TEXT

try:
    import edge_tts
except ImportError:  # بدونها يستخدم المتصفح صوته
    edge_tts = None
    print("Voice: run  python -m pip install edge-tts==7.4.2", flush=True)

UI_DIR = Path(__file__).parent.parent / "ui"
TOKEN = secrets.token_urlsafe(32)

app = Flask(
    __name__,
    template_folder=str(UI_DIR / "templates"),
    static_folder=str(UI_DIR / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 350 * 1024 * 1024
database = None  # given by main.py through setup()
_lessons = {}  # lesson id -> paths attached in the setup page

_server = None
_sessions = {}  # session id -> {"agent", "lock"}


# أصوات Gemini البشرية (رجل، امرأة)
GEMINI_VOICES = ("Charon", "Sulafat")
GEMINI_TTS = ("https://generativelanguage.googleapis.com/v1beta/models/"
              "gemini-3.8-flash-lite-tts:generateContent")
_gemini_retry_at = 0  # بعد فشل Gemini ننتظر دقيقة قبل المحاولة من جديد

# صوت احتياطي (edge-tts) لكل لغة
VOICES = {
    "ar": ("ar-SA-HamedNeural", "ar-SA-ZariyahNeural"),
    "fr": ("fr-FR-HenriNeural", "fr-FR-DeniseNeural"),
    "en": ("en-US-GuyNeural", "en-US-JennyNeural"),
}
BUSY = {
    "ar": "النموذج مشغول الآن. أعد إرسال سؤالك بعد لحظات.",
    "fr": "Le modèle est occupé. Renvoyez votre question dans un instant.",
    "en": "The model is busy. Send your question again in a moment.",
}


def setup(db):
    """main.py gives the server the one shared database."""
    global database
    database = db


def check_token(token):
    if not secrets.compare_digest(str(token).encode(), TOKEN.encode()):
        abort(403)


@app.route("/")
def index():
    check_token(request.args.get("token", ""))
    settings = database.get_settings()
    lang = settings.get("system_language", "ar")
    return render_template(
        "meet.html",
        lang=lang,
        theme=settings.get("theme_mode", "dark"),
        t=TEXT[lang]["room"],
        config={
            "token": TOKEN,
            "model": request.args.get("model", ""),
            "teacher": request.args.get("teacher", ""),
            "student": settings.get("username", ""),
            "lesson": request.args.get("lesson", ""),
            "accept": ",".join(sorted(ALLOWED_EXTENSIONS)),
            "exam": is_ielts(settings.get("curriculum")),
            "speech": {"ar": "ar-SA", "fr": "fr-FR", "en": "en-US"}.get(
                settings.get("teacher_language"), "ar-SA"),
        },
        teacher=database.get_teacher(request.args.get("teacher", "")) or {},
    )


@app.before_request
def check_api():
    if request.path.startswith("/api/"):
        check_token(request.headers.get("X-Token", ""))


@app.post("/api/start")
def start():
    data = request.get_json()
    try:
        agent = AgentWorkflow(
            data["model"],
            data["teacher"],
            database,
            permissions=database.get_settings(),
        )
    except Exception as e:
        logging.exception("Classroom error")
        return jsonify(error=str(e)), 400

    files, errors = [], []
    for path in _lessons.get(data.get("lesson"), []):
        try:
            files.append(load_file(Path(path).name, Path(path).read_bytes()))
        except (ValueError, OSError) as e:
            errors.append(str(e))
    agent.add_files(files)

    # بلا مفتاح Gemini يأتي الصوت البشري من edge-tts
    if edge_tts is None and not database.get_api_key("Google"):
        errors.append("للصوت البشري نفّذ: python -m pip install edge-tts==7.4.2 ثم أعد تشغيل البرنامج.")

    session_id = secrets.token_urlsafe(16)
    settings = database.get_settings()
    teacher = database.get_teacher(data["teacher"])
    voices = VOICES.get(settings.get("teacher_language"), VOICES["ar"])
    _sessions[session_id] = {
        "agent": agent, "lock": threading.Lock(),
        "voice": voices[teacher.get("gender") == "female"],
        "gemini_voice": GEMINI_VOICES[teacher.get("gender") == "female"],
        "busy": BUSY.get(settings.get("system_language"), BUSY["ar"]),
    }
    return jsonify(session=session_id, files=[f["name"] for f in files], errors=errors)


@app.post("/api/message")
def message():
    data = request.get_json()
    session = _sessions.get(data.get("session"))
    if session is None:
        return jsonify(error="Session not found."), 404

    image = data.get("image")
    if not (isinstance(image, str) and image.startswith("data:image/jpeg;base64,")):
        image = None

    text = str(data.get("text", ""))
    files, errors = [], []
    for item in (data.get("files") or [])[:5]:
        try:
            files.append(load_file(str(item["name"]), base64.b64decode(item["data"])))
        except (ValueError, KeyError, TypeError) as e:
            errors.append(str(e))
    if files:
        text += "\n[Attached: " + ", ".join(f["name"] for f in files) + "]"

    def events():
        def line(event):
            return json.dumps(event, ensure_ascii=False) + "\n"

        with session["lock"]:
            for error in errors:
                yield line({"type": "error", "text": error})
            if errors and not text.strip():
                return
            session["agent"].add_files(files)
            try:
                for event in session["agent"].chat_stream(text, image):
                    yield line(event)
            except ModelBusy:
                yield line({"type": "error", "text": session["busy"]})
            except Exception as e:
                logging.exception("Classroom error")
                yield line({"type": "error", "text": str(e)})

    return Response(events(), mimetype="application/x-ndjson")


def gemini_speech(text, voice):
    """WAV audio from Gemini TTS, or None if it is unavailable."""
    global _gemini_retry_at
    key = database.get_api_key("Google")
    if not key or time.time() < _gemini_retry_at:
        return None

    body = {
        "contents": [{"role": "user", "parts": [{
            "text": text,
            "speech_metadata": {"style": "warm, natural, conversational teacher"},
        }]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"voice": voice}},
        },
    }
    call = urllib.request.Request(
        GEMINI_TTS, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(call, timeout=15) as response:
            reply = json.load(response)
        return base64.b64decode(reply["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    except Exception as e:
        _gemini_retry_at = time.time() + 60
        print(f"Gemini voice unavailable: {e}", flush=True)
        return None


def edge_speech(text, voice):
    if edge_tts is None:
        return None

    async def speak():
        audio = bytearray()
        async for part in edge_tts.Communicate(text, voice).stream():
            if part["type"] == "audio":
                audio.extend(part["data"])
        return bytes(audio)

    try:
        return asyncio.run(asyncio.wait_for(speak(), 10))
    except Exception:
        logging.exception("TTS error")
        return None


@app.post("/api/tts")
def tts():
    data = request.get_json()
    session = _sessions.get(data.get("session"))
    text = str(data.get("text", "")).strip()[:1500]
    if session is None or not text:
        abort(400)

    audio = gemini_speech(text, session["gemini_voice"])
    if audio:
        return Response(audio, mimetype="audio/wav")
    audio = edge_speech(text, session["voice"])
    if audio:
        return Response(audio, mimetype="audio/mpeg")
    abort(503)  # المتصفح يستخدم صوته الخاص


@app.post("/api/end")
def end():
    _sessions.pop(request.get_json().get("session"), None)
    return jsonify(ok=True)


def start_classroom(model, teacher, files=()):
    """Start the local server once (in the background) and return the room URL."""
    global _server
    if _server is None:
        _server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=_server.serve_forever, daemon=True).start()

    lesson = secrets.token_urlsafe(8)
    _lessons[lesson] = list(files)
    query = urlencode({"token": TOKEN, "model": model, "teacher": teacher, "lesson": lesson})
    return f"http://127.0.0.1:{_server.server_port}/?{query}"
