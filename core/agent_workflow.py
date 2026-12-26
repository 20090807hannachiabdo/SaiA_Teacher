import json
import re

from core.api import AITeacher
from core.ielts import IeltsExam, is_ielts
from core.tools import run_tool, FRONTEND_TOOL_DOCS, BACKEND_TOOL_DOCS

TOOL_RULES = (
    "This is a live spoken lesson. Keep every reply short: 2 to 4 short sentences, "
    "about 50 words at most, one idea at a time, then ask the student a question. "
    "No Markdown (no **, #, bullet lists), because your reply is read aloud. "
    "Start with a short spoken sentence, then any whiteboard calls.\n"
    "Teach like a real teacher at a whiteboard: connect to the last answer, explain "
    "one step, then check it. Pen colors: blue for titles, black for text, red for "
    "key rules and mistakes, green for examples and correct answers.\n"
    "Present like a clear slideshow: use show_slide to explain (short points, not "
    "sentences), one main board tool per reply. Use write_text and shapes only for "
    "drawings, and never place items on top of each other. The board is cleared "
    "before each new reply.\n"
    "Make questions vivid and challenging: real situations and varied question "
    "types, never the same pattern twice in a row. When you ask about something on "
    "the board, mark it with point_at right after drawing it.\n"
    "Exception to the whiteboard rule: if the student asks why or asks about "
    "something already on the board, answer in words only (point_at is allowed). "
    "Never redo or regenerate a board, question or exam section unless the student "
    "asks for a new one. If a message looks like background noise, ask what they "
    "meant in a few words, with no tools.\n"
    "If the student asks where something is, answer briefly and call point_at "
    "with its exact text in find. Do not rewrite the board for that.\n"
    "The conversation may include earlier lessons. Continue from them and do not "
    "restart or repeat what was already covered.\n"
    "You MUST use the whiteboard in every reply that explains, asks a question or "
    "gives an example: write the key words, the question or the drawing on it. "
    "Example reply:\nLet us look at it together. "
    '{"tool": "write_text", "args": {"text": "2 + 3 = ?", "x": 500, "y": 120}}\n'
    "Keep text inside x 150 to 850 and break long lines. A tool call is a JSON object: "
    '{"tool": "<name>", "args": {...}}. You may write several calls, together with '
    "your explanation to the student. Always put your full explanation in the same "
    "message as your whiteboard calls. The whiteboard is 1000 wide and 600 high, "
    "(0,0) is top-left. Colors: black, red, blue, green, orange, purple.\n"
    "Available tools and their args:\n"
    + "\n".join(f"- {name}: {args}"
                for name, args in {**FRONTEND_TOOL_DOCS, **BACKEND_TOOL_DOCS}.items()
                if not name.startswith("ielts_"))  # the exam is run by the app, not by the model
    + "\nStay focused on education. If the student asks for a video, first try to "
    "explain it yourself on the whiteboard. Use open_video only if they insist or "
    "still cannot understand, and only for a video about the lesson. Never open "
    "entertainment content."
)

LANGUAGES = {"ar": "Arabic", "fr": "French", "en": "English"}


MAX_HISTORY_CHARS = 24_000


class AgentWorkflow:
    def __init__(self, model_name, teacher_name, database, permissions=None, max_steps=3):
        teacher = database.get_teacher(teacher_name)

        if teacher is None:
            raise ValueError(f"Teacher not found: {teacher_name}")

        self.database = database
        settings = database.get_settings()
        self.lesson_key = database.lesson_key(settings.get("username"), teacher_name, settings.get("subject"))
        model = database.get_model(model_name)
        if model is None:
            raise ValueError(f"Model not found: {model_name}")
        self.ai = AITeacher(model, database.get_api_key(model["provider"]))
        self.system = "\n\n".join([
            teacher["system_prompt"],
            self._lesson_context(settings),
            database.get_curriculum_prompt(settings.get("curriculum")),
            TOOL_RULES,
        ])
        self.permissions = permissions or {}
        self.max_steps = max_steps
        self.history = database.get_history(self.lesson_key)
        self.exam = IeltsExam(self) if is_ielts(settings.get("curriculum")) else None
        self.files = []  # مرفقات الحصة، تبقى مع المعلم طوال الحصة

    def add_files(self, files):
        self.files = (self.files + list(files))[-8:]

    def _lesson_context(self, settings):
        code = settings.get("teacher_language") or ""
        fields = [
            ("Student name", settings.get("username")),
            ("Subject", settings.get("subject")),
            ("Curriculum", settings.get("curriculum")),
            ("Teach in", LANGUAGES.get(code, code)),
            ("Student's initial request", settings.get("initial_prompt")),
        ]
        return "Lesson information:\n" + "\n".join(
            f"- {label}: {value}" for label, value in fields if value
        )

    def _remember(self, line):
        self.history.append(line)
        self.database.add_history(self.lesson_key, line)

    def _prompt(self):
        recent, size = [], 0
        for line in reversed(self.history[-40:]):
            size += len(line)
            if recent and size > MAX_HISTORY_CHARS:
                break
            recent.append(line)
        return self.system + "\n\n" + "\n".join(reversed(recent)) + "\nTeacher:"

    def _parse_reply(self, reply):
        """Split a model reply into (text for the student, list of tool calls)."""
        decoder = json.JSONDecoder(strict=False)  # يقبل الأسطر الجديدة داخل النص
        text, calls, i = [], [], 0

        while True:
            start = reply.find("{", i)
            if start == -1:
                text.append(reply[i:])
                break
            try:
                data, end = decoder.raw_decode(reply, start)
            except ValueError:
                text.append(reply[i:start + 1])
                i = start + 1
                continue
            if isinstance(data, dict) and "tool" in data:
                text.append(reply[i:start])
                calls.append(data)
            else:
                text.append(reply[i:end])
            i = end

        clean = "".join(text)
        if calls:
            clean = clean.replace("```json", "").replace("```", "")
        return clean.strip(" \n\t,[]") if calls else clean.strip(), calls

    def _run_call(self, call):
        if str(call.get("tool", "")).startswith("ielts_"):
            return "error: exam tools are not available"
        try:
            if "args" not in call:  # بعض النماذج تكتب الوسائط بجانب اسم الأداة
                call["args"] = {k: v for k, v in call.items() if k != "tool"}
            result = run_tool(call["tool"], call["args"], self.permissions)

            if result["target"] == "frontend":
                return "done"  # the page draws it: tool calls are sent together with the reply
            return result["result"]

        except (ValueError, PermissionError, TypeError) as e:
            return f"error: {e}"

    def _split_stream(self, pieces, raw):
        """Yield ("text", str) as soon as it is safe to show, and ("call", dict)
        as soon as a tool call's JSON is complete."""
        decoder = json.JSONDecoder(strict=False)  # يقبل الأسطر الجديدة داخل النص
        buffer, held = "", ""

        for piece in pieces:
            raw.append(piece)
            buffer += held + piece
            # نؤخر علامة ```json إذا وصل جزء منها فقط
            partial = re.search(r"`{1,3}(j(s(on?)?)?)?\Z", buffer)
            held = partial.group() if partial else ""
            buffer = re.sub(r"```(?:json)?", "", buffer[:len(buffer) - len(held)])

            while buffer:
                start = buffer.find("{")

                if start != 0:
                    text = buffer if start == -1 else buffer[:start]
                    yield "text", text
                    buffer = buffer[len(text):]
                    continue

                rest = buffer[1:].lstrip()
                if rest and rest[0] not in '"}':
                    yield "text", "{"
                    buffer = buffer[1:]
                    continue
                try:
                    data, end = decoder.raw_decode(buffer)
                except ValueError:
                    break  # ننتظر بقية الـ JSON
                if isinstance(data, dict) and "tool" in data:
                    yield "call", data
                else:
                    yield "text", buffer[:end]
                buffer = buffer[end:]

        buffer = re.sub(r"```(?:json)?", "", buffer + held)
        # إصلاح أخطاء JSON الشائعة: شرطة مائلة منفردة أو فاصلة زائدة
        buffer = re.sub(r'\\(?![\\/"bfnrtu])', r'\\\\', buffer)
        buffer = re.sub(r",\s*([}\]])", r"\1", buffer)
        if buffer:
            text, calls = self._parse_reply(buffer)
            if text and '"tool"' not in text:
                yield "text", text
            for call in calls:
                yield "call", call

    def chat_stream(self, student_message, image=None):
        """Yield events for the page while the model is still writing."""
        events = self.exam.handle(student_message) if self.exam else None
        if events is not None:
            self._remember(f"Student: {student_message}")
            for event in events:
                if event["type"] == "text":
                    self._remember("Teacher: " + event["text"])
                yield event
            return
        self._remember(f"Student: {student_message}")

        for step in range(self.max_steps + 1):
            last = step == self.max_steps
            if last:
                self.history.append("System: No more tools now. Explain to the student in plain text.")

            raw, notes, said = [], [], False
            pieces = self.ai.stream(self._prompt(), image, self.files)

            for kind, value in self._split_stream(pieces, raw):
                if kind == "text":
                    said = said or bool(value.strip())
                    yield {"type": "text", "text": value}
                elif not last:
                    note = self._run_call(value)
                    notes.append(f"Tool result ({value['tool']}): {note}")
                    if note == "done":
                        yield {"type": "tool", "tool": value["tool"], "args": value.get("args")}

            print("Model reply:", "".join(raw), flush=True)
            self._remember("Teacher: " + "".join(raw))
            self.history.extend(notes)

            if last or not notes:
                return
            if said and all(n.endswith(": done") for n in notes):
                return
