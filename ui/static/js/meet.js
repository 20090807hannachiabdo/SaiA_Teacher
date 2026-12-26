// التفاعل العادي للصفحة: المحادثة، السمع، الكلام، الكاميرا، المؤقت، الأزرار
(() => {
    const $ = (id) => document.getElementById(id);
    let session = null, ready = false, busy = false, paused = false, ended = false, seconds = 0;
    let camera = null, request = null;

    function refresh() {
        const locked = !ready || busy || paused || ended;
        $("input").disabled = $("send").disabled = $("attach").disabled = locked;
        document.querySelectorAll("#exam-bar button").forEach((b) => (b.disabled = locked));
        $("status").textContent =
            ended ? T.ended : paused ? T.paused : busy ? T.thinking
            : speaking ? T.speaking : listening ? T.listening : ready ? T.ready : T.connecting;
        syncMic();
    }

    function addMessage(kind, content) {
        const node = document.createElement("div");
        node.className = `msg ${kind}`;
        node.dir = "auto";
        node.textContent = content;
        $("messages").appendChild(node);
        $("messages").scrollTop = $("messages").scrollHeight;
        return node;
    }

    function showBoard(open) {
        $("room").classList.toggle("board-open", open);
        $("toggle-board").textContent = open ? T.call : T.board;
    }

    window.addEventListener("board-change", (event) => showBoard(event.detail));

    // ---------- المرفقات: زر، لصق، أو سحب وإفلات ----------
    let files = [];

    function renderFiles() {
        $("chips").hidden = !files.length;
        $("chips").replaceChildren(...files.map((file) => {
            const chip = document.createElement("div");
            chip.className = "chip";
            const name = document.createElement("span");
            name.dir = "auto";
            name.textContent = file.name;
            const remove = document.createElement("button");
            remove.type = "button";
            remove.textContent = "✕";
            remove.onclick = () => {
                files = files.filter((f) => f !== file);
                renderFiles();
            };
            chip.append(name, remove);
            return chip;
        }));
    }

    function addFiles(list) {
        if (ended) return;
        for (const file of list) {
            if (files.length >= 5 || file.size > (/\.pdf$/i.test(file.name) ? 50 : 15) * 1024 * 1024) {
                addMessage("error", `${file.name}: ${T.too_many}`);
            } else {
                files.push(file);
            }
        }
        renderFiles();
    }

    const encode = (file) => new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve({ name: file.name, data: reader.result.split(",")[1] || "" });
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(file);
    });

    $("attach").onclick = () => $("file").click();
    $("file").onchange = () => {
        addFiles($("file").files);
        $("file").value = "";
    };
    document.addEventListener("paste", (event) => {
        if (event.clipboardData?.files.length) {
            event.preventDefault();
            addFiles(event.clipboardData.files);
        }
    });
    const aside = document.querySelector("aside");
    document.addEventListener("dragover", (event) => {
        event.preventDefault();
        aside.classList.add("dragging");
    });
    document.addEventListener("dragleave", () => aside.classList.remove("dragging"));
    document.addEventListener("drop", (event) => {
        event.preventDefault();
        aside.classList.remove("dragging");
        addFiles(event.dataTransfer.files);
    });

    // ---------- مؤشر الانتظار ----------
    let waiting = null, waitTimer = null;

    function showWait(fixed) {
        if (!waiting) {
            waiting = addMessage("teacher waiting", "");
            waiting.innerHTML = '<span class="dots"><i></i><i></i><i></i></span><span></span>';
        }
        $("messages").appendChild(waiting);
        $("messages").scrollTop = $("messages").scrollHeight;
        clearInterval(waitTimer);
        const label = waiting.lastElementChild;
        const started = Date.now();
        const update = () => {
            const s = (Date.now() - started) / 1000;
            label.textContent = fixed || (s > 10 ? T.wait_slow
                : T.wait[Math.min(T.wait.length - 1, Math.floor(s / 1.3))]);
        };
        update();
        waitTimer = setInterval(update, 300);
    }

    function hideWait() {
        clearInterval(waitTimer);
        waiting?.remove();
        waiting = null;
    }

    // ---------- Meeting settings ----------
    // Saved in a cookie: the local server gets a new port on each run, which would reset localStorage
    const prefs = { delay: 3, voice: 1, rate: 1, volume: 1, size: 14 };
    try {
        Object.assign(prefs, JSON.parse(decodeURIComponent(document.cookie.match(/saia_prefs=([^;]+)/)[1])));
    } catch { /* first visit: keep the defaults */ }

    const WORDS = {
        ar: { title: "إعدادات الحصة", delay: "إرسال كلامي بعد صمت", voice: "صوت المعلم", rate: "سرعة الصوت",
              volume: "مستوى الصوت", size: "حجم خط المحادثة", on: "مفعّل", off: "مغلق", s: "ث" },
        fr: { title: "Réglages du cours", delay: "Envoyer après un silence de", voice: "Voix du professeur", rate: "Vitesse de la voix",
              volume: "Volume", size: "Taille du texte", on: "Activée", off: "Coupée", s: "s" },
        en: { title: "Meeting settings", delay: "Send my speech after silence of", voice: "Teacher voice", rate: "Voice speed",
              volume: "Volume", size: "Chat text size", on: "On", off: "Off", s: "s" },
    };
    const W = WORDS[document.documentElement.lang] || WORDS.en;
    const OPTIONS = {
        delay: [1, 3, 5].map((v) => [v, `${v} ${W.s}`]),
        voice: [[1, W.on], [0, W.off]],
        rate: [[0.85, "0.85×"], [1, "1×"], [1.15, "1.15×"], [1.3, "1.3×"]],
        volume: [[0.3, "30%"], [0.6, "60%"], [1, "100%"]],
        size: [[14, "A"], [16, "A+"], [19, "A++"]],
    };

    const textStyle = document.head.appendChild(document.createElement("style"));

    function applyPrefs() {
        textStyle.textContent = `.msg { font-size: ${prefs.size}px; }`;
        if (player) {
            player.volume = prefs.volume;
            player.playbackRate = prefs.rate;
        }
    }

    function buildSettings() {
        const box = document.createElement("dialog");
        box.style.cssText = "margin:auto;width:min(380px,92vw);padding:20px;border:1px solid var(--line);"
            + "border-radius:var(--radius);background:var(--card);color:var(--fg)";
        const title = box.appendChild(document.createElement("h3"));
        title.textContent = `⚙ ${W.title}`;
        Object.entries(OPTIONS).forEach(([key, choices]) => {
            const row = box.appendChild(document.createElement("label"));
            row.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:14px";
            row.appendChild(document.createElement("span")).textContent = W[key];
            const select = row.appendChild(document.createElement("select"));
            select.style.cssText = "padding:6px 12px;border-radius:10px;border:0;background:var(--soft);color:var(--fg);font:inherit";
            choices.forEach(([value, label]) => select.add(new Option(label, value)));
            select.value = prefs[key];
            select.onchange = () => {
                prefs[key] = Number(select.value);
                document.cookie = `saia_prefs=${encodeURIComponent(JSON.stringify(prefs))};max-age=31536000;path=/;SameSite=Strict`;
                if (key === "voice" && !prefs.voice) {
                    hush();
                    refresh();
                }
                applyPrefs();
            };
        });
        const close = box.appendChild(document.createElement("button"));
        close.textContent = "✓";
        close.style.cssText = "display:block;width:100%;margin-top:18px";
        close.onclick = () => box.close();
        document.body.appendChild(box);

        const open = document.createElement("button");
        open.textContent = "⚙";
        open.title = W.title;
        open.setAttribute("aria-label", W.title);
        open.onclick = () => box.showModal();
        $("end").before(open);
    }

    // ---------- الكلام (المعلم يتكلم) ----------
    // الصوت يأتي من الخادم، وصوت المتصفح احتياطي
    let speaking = 0, pending = "", turn = 0, player = null;
    let queue = Promise.resolve();

    function playAudio(blob) {
        return new Promise((done) => {
            const url = URL.createObjectURL(blob);
            const end = () => { URL.revokeObjectURL(url); done(); };
            player = new Audio(url);
            applyPrefs();
            player.onended = player.onerror = end;
            player.play().catch(end);
        });
    }

    function browserSay(text) {
        return new Promise((done) => {
            if (!window.speechSynthesis) return done();
            const u = new SpeechSynthesisUtterance(text);
            u.lang = CONFIG.speech;
            u.rate = prefs.rate;
            u.volume = prefs.volume;
            u.voice = speechSynthesis.getVoices()
                .find((v) => v.lang.startsWith(CONFIG.speech.slice(0, 2))) || null;
            u.onend = u.onerror = done;
            speechSynthesis.speak(u);
        });
    }

    function say(text) {
        text = text.replace(/[*#_`]/g, "").trim();
        if (!text || paused || ended || !prefs.voice) return;
        const current = turn;
        // نطلب الصوت فوراً، ونشغّل الجمل بالترتيب
        const audio = post("tts", { session, text })
            .then((r) => (r.ok ? r.blob() : null))
            .catch(() => null);
        speaking++;
        refresh();
        queue = queue.then(async () => {
            const blob = await audio;
            if (current !== turn) return;
            hideWait();
            await (blob ? playAudio(blob) : browserSay(text));
            if (current !== turn) return;
            speaking--;
            refresh();
        });
    }

    // الجملة الأولى فوراً، ثم باقي الرد دفعة واحدة (صوت متصل وطلبات أقل)
    let opened = false;

    function sayStream(chunk, final = false) {
        pending += chunk;
        const match = !opened && pending.match(/^[\s\S]*?(?:[.!?؟](?=\s)|\n)/);
        if (match) {
            opened = true;
            say(match[0]);
            pending = pending.slice(match[0].length);
        }
        if (final) {
            say(pending);
            pending = "";
            opened = false;
        }
    }

    function hush() {
        turn++;
        queue = Promise.resolve();
        pending = "";
        opened = false;
        speaking = 0;
        hideWait();
        player?.pause();
        window.speechSynthesis?.cancel();
    }

    // ---------- السمع (المايكروفون) ----------
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    let micOn = false, listening = false, recognizer = null;

    // Wait for the student to finish: longer if the sentence sounds unfinished
    const THINKING_EXTRA = 4;  // seconds added when the sentence sounds unfinished
    const UNFINISHED = new Set(("and but or because so if then that which with to of in the a an my is are i "
        + "um uh er erm well like et mais ou parce donc que de le la un une euh "
        + "و أو لكن لأن إن أن ثم في من على إلى الذي التي يعني مثلا مم آآ امم").split(" "));
    let heard = [], silence = null;

    function hear(event) {
        const results = [...event.results].slice(event.resultIndex);
        const talk = window.holdSpeech;
        const finals = results.filter((r) => r.isFinal).map((r) => r[0].transcript.trim());
        if (talk?.card.isConnected) return talk.words.push(...finals);
        // Ignore sounds while an exam sheet is waiting for its answers
        if (examOpen()) return;
        // Ignore noise: very short speech that the browser itself doubts
        heard.push(...results.filter((r) => r.isFinal && !(r[0].confidence > 0 && r[0].confidence < 0.5
            && r[0].transcript.trim().split(/\s+/).length < 3)).map((r) => r[0].transcript.trim()));
        // Any new sound restarts the wait
        const speakingNow = results.filter((r) => !r.isFinal).map((r) => r[0].transcript).join(" ");
        waitForEnd(`${heard.join(" ")} ${speakingNow}`);
    }

    const examOpen = () => !!document.querySelector("#board .exam");

    // The test ended or was stopped: an unanswered sheet must not block the board and the microphone
    function endExam() {
        document.querySelectorAll("#board .exam").forEach((node) => node.classList.remove("exam"));
        window.holdSpeech = null;
    }

    buildSettings();
    applyPrefs();

    // IELTS buttons send the exact words that the backend understands
    $("exam-bar").hidden = !CONFIG.exam;
    $("exam-bar").onclick = (event) => {
        const word = event.target.closest("button")?.dataset.say;
        if (word) window.studentAnswer(word);
    };

    function waitForEnd(said) {
        clearTimeout(silence);
        const last = said.trim().toLowerCase().split(/\s+/).pop().replace(/[.,!?؟،…]/g, "");
        silence = setTimeout(() => {
            if (!heard.length || !ready || busy || paused || ended || !micOn || examOpen()) return;
            // Thinking sounds alone are not an answer
            if (heard.join(" ").split(/\s+/).every((w) => /^(um+|uh+|er+m?|euh|مم+|آ+|امم+)[.,…]*$/i.test(w))) return;
            const text = heard.join(" ");
            heard = [];
            send(text);
        }, (prefs.delay + (UNFINISHED.has(last) ? THINKING_EXTRA : 0)) * 1000);
    }

    function syncMic() {
        const should = micOn && ready && !busy && !paused && !ended && !speaking;
        if (should && !recognizer) {
            recognizer = new Recognition();
            recognizer.lang = CONFIG.speech;
            recognizer.onstart = () => { listening = true; refresh(); };
            recognizer.continuous = true;
            recognizer.interimResults = true;
            recognizer.onresult = hear;
            recognizer.onerror = (event) => {
                if (["not-allowed", "service-not-allowed", "audio-capture", "network"].includes(event.error)) {
                    micOn = false;
                    $("mic").setAttribute("aria-pressed", "false");
                    addMessage("error", `${T.denied} (${event.error})`);
                }
            };
            recognizer.onend = () => {
                recognizer = null;
                listening = false;
                setTimeout(refresh, 300);
            };
            recognizer.start();
        } else if (!should && recognizer) {
            recognizer.abort();
        }
    }

    $("mic").onclick = () => {
        if (!Recognition) return addMessage("error", T.unsupported);
        micOn = !micOn;
        heard = [];
        clearTimeout(silence);
        $("mic").setAttribute("aria-pressed", String(micOn));
        refresh();
    };

    // ---------- الكاميرا ----------
    function stopCamera() {
        camera?.getTracks().forEach((track) => track.stop());
        camera = null;
        $("camera").srcObject = null;
        $("camera").hidden = true;
        $("cam").setAttribute("aria-pressed", "false");
    }

    async function startCamera(deviceId) {
        $("cam").disabled = $("cameras").disabled = true;
        try {
            stopCamera();
            const video = deviceId ? { deviceId: { exact: deviceId } } : true;
            const stream = await navigator.mediaDevices.getUserMedia({ video });
            if (ended) return stream.getTracks().forEach((track) => track.stop());
            camera = stream;
            $("camera").srcObject = stream;
            $("camera").hidden = false;
            $("cam").setAttribute("aria-pressed", "true");
            await listCameras();
        } catch {
            addMessage("error", T.denied);
        } finally {
            $("cam").disabled = $("cameras").disabled = ended;
        }
    }

    // Names are available only after camera permission is granted
    async function listCameras() {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const cameras = devices.filter((d) => d.kind === "videoinput" && d.deviceId);
        const current = camera?.getVideoTracks()[0].getSettings().deviceId || $("cameras").value;
        $("cameras").replaceChildren(...cameras.map((d, i) =>
            new Option(d.label || `${T.camera} ${i + 1}`, d.deviceId)));
        if (cameras.some((d) => d.deviceId === current)) $("cameras").value = current;
        $("cameras").hidden = cameras.length < 2;
    }

    $("cam").onclick = () => (camera ? stopCamera() : startCamera($("cameras").value));
    $("cameras").onchange = () => {
        if (camera) startCamera($("cameras").value);
    };
    navigator.mediaDevices?.addEventListener("devicechange", () => listCameras().catch(() => {}));

    function frame() {
        const video = $("camera");
        if (!camera || !video.videoWidth) return null;
        const canvas = document.createElement("canvas");
        canvas.width = Math.min(512, video.videoWidth);
        canvas.height = Math.round(canvas.width * video.videoHeight / video.videoWidth);
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
        return canvas.toDataURL("image/jpeg", 0.65);
    }

    // ---------- الاتصال بـ Python ----------
    function post(path, body, signal) {
        return fetch(`/api/${path}`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Token": CONFIG.token },
            body: JSON.stringify(body),
            signal,
        });
    }

    async function send(text) {
        text = text.trim();
        if ((!text && !files.length) || !ready || busy || paused || ended) return;
        const attached = files;
        files = [];
        renderFiles();
        text = text || T.explain_files;
        addMessage("student", [text, ...attached.map((f) => `📎 ${f.name}`)].join("\n"));
        busy = true;
        refresh();
        hush();
        showWait();

        let bubble = null, content = "", got = false, drawn = false, sheet = false;
        const handle = (event) => {
            if (event.type === "text") {
                content += event.text;
                if (!content.trim()) return;
                if (!bubble) {
                    hideWait();
                    bubble = addMessage("teacher", "");
                    showWait(T.wait_voice);
                }
                bubble.textContent = content.trim().replace(/\n\s*\n+/g, "\n\n");
                $("messages").scrollTop = $("messages").scrollHeight;
                sayStream(event.text);
                got = true;
            } else if (event.type === "tool") {
                // Never replace an unanswered exam sheet
                if (examOpen() && event.tool !== "point_at") return;
                // An IELTS sheet fills the board: nothing else is drawn over it
                if (event.tool.startsWith("ielts_")) sheet = true;
                else if (sheet && event.tool !== "point_at") return;
                if (event.tool !== "clear_board") showWait(T.wait_board);
                // A new explanation starts on a clean board (plots keep their axes)
                if (!drawn && !["plot_points", "point_at"].includes(event.tool)) runTool("clear_board");
                drawn = true;
                runTool(event.tool, event.args);
                got = true;
            } else if (event.type === "exam_end") {
                endExam();
            } else if (event.type === "error") {
                addMessage("error", event.text);
                got = true;
            }
        };

        try {
            request = new AbortController();
            const encoded = await Promise.all(attached.map(encode));
            const response = await post("message", { session, text, image: frame(), files: encoded }, request.signal);
            if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error || T.lost);
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                buffer = lines.pop();
                lines.filter(Boolean).forEach((line) => handle(JSON.parse(line)));
            }
            if (!got) addMessage("error", T.no_reply);
            sayStream("", true);
        } catch (error) {
            if (error.name !== "AbortError") addMessage("error", error.message || T.lost);
        }
        request = null;
        busy = false;
        if (!speaking) hideWait();
        refresh();
    }

    // Called by the quiz on the board
    window.studentAnswer = (answer) => {
        if (!ready || busy || paused || ended) return false;
        send(answer);
        return true;
    };

    $("form").onsubmit = (event) => {
        event.preventDefault();
        if (!ready || busy || paused || ended) return;
        const value = $("input").value;
        $("input").value = "";
        send(value);
    };

    post("start", { model: CONFIG.model, teacher: CONFIG.teacher, lesson: CONFIG.lesson })
        .then(async (response) => {
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || T.lost);
            session = data.session;
            ready = true;
            if (data.files.length) addMessage("teacher", `${T.loaded}:\n` + data.files.map((n) => `📎 ${n}`).join("\n"));
            data.errors.forEach((error) => addMessage("error", error));
            refresh();
            // "Start IELTS test" in the settings page opens the room with this flag
            if (new URLSearchParams(location.search).has("autostart")) send("start");
        })
        .catch((error) => {
            addMessage("error", error.message);
            $("status").textContent = T.lost;
        });

    // ---------- المؤقت والأزرار ----------
    setInterval(() => {
        if (!ready || paused || ended) return;
        seconds++;
        const pad = (n) => String(n).padStart(2, "0");
        $("timer").textContent = `${pad(Math.floor(seconds / 60))}:${pad(seconds % 60)}`;
    }, 1000);

    $("pause").onclick = () => {
        paused = !paused;
        if (paused) hush();
        $("pause").textContent = paused ? T.resume : T.pause;
        refresh();
    };

    $("toggle-board").onclick = () => showBoard(!$("room").classList.contains("board-open"));

    $("end").onclick = () => {
        if (!confirm(T.confirm_end)) return;
        ended = true;
        micOn = false;
        request?.abort();
        hush();
        stopCamera();
        $("mic").setAttribute("aria-pressed", "false");
        post("end", { session }).catch(() => {});
        ["mic", "cam", "cameras", "pause", "end"].forEach((id) => ($(id).disabled = true));
        refresh();
    };
})();
