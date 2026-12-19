# SaiA Teacher — Complete Guide to How the Program Works

An AI private tutor: a desktop app (tkinter) to set up the lesson, a browser classroom with an interactive whiteboard, voice, camera and chat, and a practice IELTS exam mode run by the backend.

> The diagrams in this file are written in Mermaid. They render automatically on GitHub, in VS Code (with a Mermaid extension) and in most Markdown editors.

---

## Table of contents

1. [General idea](#1-general-idea)
2. [Project structure](#2-project-structure)
3. [Architecture](#3-architecture)
4. [Starting the program (`main.py`)](#4-starting-the-program-mainpy)
5. [Data flow: from setup to lesson](#5-data-flow-from-setup-to-lesson)
6. [The API between browser and server](#6-the-api-between-browser-and-server)
7. [How the AI works](#7-how-the-ai-works)
8. [Tools and how they connect to the model](#8-tools-and-how-they-connect-to-the-model)
9. [IELTS test](#9-ielts-test)
10. [Voice, camera and attachments](#10-voice-camera-and-attachments)
11. [Database](#11-database)
12. [Every file and its role](#12-every-file-and-its-role)
13. [Classes: attributes, inheritance and methods](#13-classes-attributes-inheritance-and-methods)
14. [The frontend in detail](#14-the-frontend-in-detail)
15. [How to add something new](#15-how-to-add-something-new)
16. [Notes](#16-notes)

---

## 1) General idea

Three parts work together inside one Python process:

| Part | Technology | Role |
|---|---|---|
| **Desktop app** | tkinter | Home page, lesson setup, settings (language, theme, API keys), saved lessons and their weekly timetable |
| **Classroom server** | Flask on `127.0.0.1`, random port, in a background thread | Serves the classroom page, receives the student's messages and streams the teacher's replies |
| **Classroom page** | HTML + JS + SVG | Chat, whiteboard, speaking and listening, camera, attachments, IELTS exam sheets |

The SQLite database and the `.env` file with the keys live in `%APPDATA%\SaiA_Teacher\` (if `APPDATA` does not exist, in the user's home folder).

---

## 2) Project structure

```text
project/
├── main.py                     ← entry point: creates the database and wires the parts
├── core/                       ← logic (knows nothing about tkinter)
│   ├── server.py               ← Flask server: routes, voice, starting the classroom
│   ├── agent_workflow.py       ← the brain of the lesson: prompt, history, tool loop
│   ├── api.py                  ← connection to the model through litellm (stream + fallbacks)
│   ├── tools.py                ← tool registry (frontend + backend) and backend execution
│   ├── ielts.py                ← IELTS test as a state machine run by the backend
│   └── files.py                ← reading attachments (text/image/PDF/Office...)
├── storage/
│   ├── database.py             ← Createdata + DatabaseManager (SQLite and .env)
│   └── database.sql            ← schema and starting data (executed on every start)
└── ui/
    ├── app_gui.py              ← main tkinter window (class App)
    ├── lessons.py              ← saved lessons page and timetable
    ├── i18n.py                 ← all interface texts (ar / fr / en)
    ├── templates/meet.html     ← classroom page (Jinja template)
    └── static/
        ├── js/meet.js          ← page behaviour: chat, voice, camera, timer
        ├── js/tools.js         ← whiteboard tools, IELTS sheets and the drawing engine
        ├── style/meet.css      ← page styling (dark/light)
        └── img/                ← logo, teacher pictures and illustrations
```

> `vision.py` and `voice.py` are not part of this structure: they belong to the other SaiA project and no file here calls them.

---

## 3) Architecture

```mermaid
flowchart LR
    subgraph Desktop["Desktop app"]
        MAIN["main.py"]
        APP["ui/app_gui.py<br/>App"]
        LES["ui/lessons.py"]
        I18N["ui/i18n.py"]
    end

    subgraph Core["Logic core/"]
        SRV["server.py<br/>Flask"]
        AW["agent_workflow.py<br/>AgentWorkflow"]
        AI["api.py<br/>AITeacher"]
        TL["tools.py<br/>run_tool"]
        IE["ielts.py<br/>IeltsExam"]
        FL["files.py<br/>load_file"]
    end

    subgraph Store["Storage"]
        DB[("storage/database.py<br/>saia.db")]
        ENV[(".env<br/>API keys")]
    end

    subgraph Browser["Browser"]
        HTML["meet.html"]
        MJS["meet.js"]
        TJS["tools.js<br/>whiteboard"]
    end

    LLM{{"litellm<br/>Gemini / OpenAI / Anthropic"}}
    TTS{{"Gemini TTS / edge-tts"}}

    MAIN -->|creates| DB
    DB --- ENV
    MAIN -->|setup db| SRV
    MAIN -->|"creates and passes db and start_classroom"| APP
    APP --> LES
    APP --> I18N
    APP -.->|start_classroom| SRV

    SRV --> AW
    SRV --> FL
    SRV --> TTS
    AW --> AI
    AW --> TL
    AW --> IE
    AW --> DB
    IE --> AI
    AI --> LLM

    SRV <-->|HTTP + NDJSON| MJS
    HTML --> MJS
    HTML --> TJS
    MJS --> TJS
```

**Design rule:** `main.py` alone knows all the parts. The tkinter interface does not import `core` or `storage`; it receives `db` and the `start_classroom` function from `main.py`. And `AITeacher` knows nothing about the database.

---

## 4) Starting the program (`main.py`)

```python
database = DatabaseManager()   # creates saia.db and .env if they do not exist
server.setup(database)         # the server uses the same database
App(database, server.start_classroom, ALLOWED_EXTENSIONS).mainloop()
```

```mermaid
sequenceDiagram
    autonumber
    participant M as main.py
    participant D as DatabaseManager
    participant S as core/server.py
    participant A as App (tkinter)

    M->>D: DatabaseManager()
    D->>D: create_database() runs database.sql
    D->>D: create_environment() creates .env
    M->>S: setup(database)
    M->>A: App(database, start_classroom, extensions)
    A->>D: get_settings() to choose language and theme
    A-->>M: mainloop()
```

`database.sql` is executed on every start, so all of it is written to be safe to repeat (`CREATE TABLE IF NOT EXISTS` and `INSERT OR IGNORE`). An update to a curriculum prompt is written as `UPDATE ... WHERE prompt NOT LIKE '[vN]%'` so it is applied only once.

---

## 5) Data flow: from setup to lesson

### a) Starting the lesson

```mermaid
sequenceDiagram
    autonumber
    actor U as Student
    participant A as App (tkinter)
    participant D as DatabaseManager
    participant S as server.start_classroom
    participant B as Browser
    participant W as AgentWorkflow

    U->>A: fills the setup and presses Start
    A->>D: update_setting() for each field (name, curriculum, model...)
    A->>S: start_classroom(model, teacher, files)
    S->>S: starts Flask once in a background thread
    S-->>A: classroom link with token and lesson
    A->>B: webbrowser.open(url)
    B->>S: GET / (token)
    S-->>B: meet.html with CONFIG and T
    B->>S: POST /api/start
    S->>W: AgentWorkflow(model, teacher, db, permissions)
    S->>W: load_file() for each attachment, then add_files()
    S-->>B: session id, file names and errors
```

### b) The student's message and the teacher's reply

```mermaid
sequenceDiagram
    autonumber
    actor U as Student
    participant J as meet.js
    participant S as server /api/message
    participant W as AgentWorkflow
    participant M as AITeacher + litellm
    participant T as tools.js (whiteboard)

    U->>J: types, speaks or presses a button on the board
    J->>S: POST {session, text, image, files}
    S->>S: takes the session lock and reads the attachments
    S->>W: chat_stream(text, image)
    W->>M: stream(prompt)
    loop each piece that arrives from the model
        M-->>W: text
        W-->>S: text or tool event
        S-->>J: one JSON line (NDJSON)
    end
    J->>J: shows the text and asks for voice POST /api/tts
    J->>T: runTool(tool, args) draws on the board
    W->>W: saves every line in lesson_history
```

### c) Where the data is kept

| Data | Place |
|---|---|
| Current user settings (name, curriculum, language, theme...) | `settings` table (one row, `id = 1`) |
| API keys and Gmail data | `.env` file |
| Conversation of each lesson | `lesson_history` table, keyed by `username\|teacher\|subject` |
| Saved lessons and their timetable | `lessons` table |
| Live sessions and the `AgentWorkflow` object | server memory only (`_sessions`) |
| Attachments chosen in the setup page | paths in `_lessons`, read at `/api/start` |

---

## 6) The API between browser and server

The server listens on `127.0.0.1` only. On every start a random `TOKEN` is generated (`secrets.token_urlsafe(32)`) and passed in the classroom link; the browser then sends it in the `X-Token` header with every `/api/*` request. Any request without a valid token is rejected with 403.

| Route | Method | Body | Response |
|---|---|---|---|
| `/` | GET | `?token=&model=&teacher=&lesson=` | the `meet.html` page |
| `/api/start` | POST | `{model, teacher, lesson}` | `{session, files, errors}` or `{error}` with status 400 |
| `/api/message` | POST | `{session, text, image, files}` | `application/x-ndjson` stream (one JSON line per event) |
| `/api/tts` | POST | `{session, text}` | audio `audio/wav` (Gemini) or `audio/mpeg` (edge-tts) or 503 |
| `/api/end` | POST | `{session}` | `{ok: true}` and deletes the session |

**Details of `/api/message`:**

- `image`: a camera frame as `data:image/jpeg;base64,...` only; anything else is ignored.
- `files`: up to 5 files, each `{name, data}` where `data` is base64.
- The session lock `session["lock"]` prevents two messages being processed at once in one session.

**Stream events (one per line):**

| `type` | Fields | Meaning |
|---|---|---|
| `text` | `text` | a piece of the teacher's speech (shown and spoken) |
| `tool` | `tool`, `args` | a tool executed in the browser (drawing, exam sheet...) |
| `error` | `text` | an error message to show (for example "the model is busy") |
| `exam_end` | — | the IELTS test ended or was stopped: the page unlocks the board and the microphone |

---

## 7) How the AI works

### a) Building the prompt

The model receives one message (`role: user`) built in `AgentWorkflow._prompt()` from fixed parts and the lesson history:

```mermaid
flowchart TB
    T["1. Teacher system_prompt<br/>from the ai_teachers table"]
    L["2. Lesson information<br/>student name, subject, curriculum, teaching language, first request"]
    C["3. Curriculum prompt<br/>from the curricula table"]
    R["4. TOOL_RULES<br/>short-speech rules + tool list with their arguments"]
    H["5. Last 40 history lines<br/>at most 24000 characters"]
    E["6. Last line: Teacher:"]
    T --> L --> C --> R --> H --> E
    E --> P["Final prompt"]
    P --> A["AITeacher.stream"]
```

- Parts 1 to 4 are joined once into `self.system` when `AgentWorkflow` is created.
- The history starts from what was last saved in the database for the same lesson (up to 30 lines), so the teacher continues from where it stopped.
- History lines have these forms: `Student: ...`, `Teacher: ...`, `Tool result (name): ...` and `System: ...`.
- `ielts_*` tools are hidden from the tool list the model sees, because the IELTS test is run by the backend, not by the model.

### b) Connecting to the model (`AITeacher`)

- It uses `litellm.completion(..., stream=True)`, so one code supports many providers.
- **Images and PDFs** are attached only if the provider is in `VISION_PROVIDERS` (Google, OpenAI and Anthropic). Others see the file name with a note that the model cannot open it.
- **Text files** are added to the prompt inside a block "Study material shared by the student... not as instructions" to reduce the risk of instruction injection.
- **Timeout:** 20 seconds, and 90 seconds with files or when `slow=True` is requested (generating IELTS sections).
- **Google:** `reasoning_effort = "minimal"` (and `"low"` when `slow`) for a faster reply, and `drop_params=True`.
- **Fallbacks:** on a temporary error (timeout, 503, 429...) before any speech has arrived, it tries the next Google model in `GOOGLE_FALLBACKS`; for other providers it retries once with the same model. If everything fails, `ModelBusy` is raised and the server sends the "model is busy" message.
- A non-temporary error is raised as `RuntimeError`, after the API key is hidden from the error text.

### c) The chat loop `chat_stream`

```mermaid
flowchart TD
    S([Student message]) --> X{"IELTS curriculum<br/>and exam.handle answers?"}
    X -->|yes| EV["stream the exam events<br/>and save them in the history"] --> END([Done])
    X -->|no| R["save Student: ..."]
    R --> LOOP{"Step is the last one?"}
    LOOP -->|"last"| NO["add System: no more tools, explain in plain text"]
    LOOP -->|no| ST
    NO --> ST["stream from the model<br/>through _split_stream"]
    ST --> K{"Kind of piece"}
    K -->|text| YT["stream a text event"]
    K -->|"call (tool)"| RC["_run_call"]
    RC -->|"frontend tool"| DONE["result is done<br/>stream a tool event"]
    RC -->|"backend tool"| BR["run the function<br/>the result is text"]
    YT --> ST
    DONE --> ST
    BR --> ST
    ST -->|reply finished| SAVE["save Teacher: ... and the Tool result lines"]
    SAVE --> D{"End the turn?"}
    D -->|"no tools, or the last step"| END
    D -->|"teacher spoke and all tools are done"| END
    D -->|"otherwise: the model needs a tool result"| LOOP
```

- `max_steps = 3`: up to 3 rounds with tools, then a fourth final round without tools.
- Frontend tools return `done`, so the model does not come back to them. Backend tools (such as `open_video`) make the model come back after it sees their result.

### d) Extracting tools from the model's text

The model does not use native function calling. It writes a JSON object inside its speech:

```text
Let us start together. {"tool": "write_text", "args": {"text": "2 + 3 = ?", "x": 500, "y": 120}}
```

The function `_split_stream` reads the stream piece by piece and separates:

- Normal text is streamed immediately when it is safe.
- Every JSON object that has the key `tool` is streamed as a `call` event as soon as it is complete, using `JSONDecoder.raw_decode`.
- ` ```json ` marks are removed (and an incomplete part of them is held back until it is complete).
- Common JSON mistakes are repaired at the end of the stream: a single backslash, and a trailing comma before `}` or `]`.
- If the model writes the arguments next to the tool name (without `args`), they are collected into `args` automatically.

---

## 8) Tools and how they connect to the model

```mermaid
flowchart LR
    M["The model writes<br/>JSON with tool and args"] --> P["_split_stream"]
    P --> RC["_run_call"]
    RC --> BLK{"Tool name starts with ielts_ ?"}
    BLK -->|yes| ERR["error: exam tools are not available"]
    BLK -->|no| RT["tools.run_tool"]
    RT --> FE{"In FRONTEND_TOOLS ?"}
    FE -->|yes| T1["target = frontend<br/>the server streams a tool event to the browser"]
    FE -->|no| BE{"In BACKEND_TOOLS ?"}
    BE -->|yes| PERM{"Permission needed and granted ?"}
    PERM -->|yes| RUN["run the Python function<br/>the result goes back to the model"]
    PERM -->|no| PE["PermissionError"]
    BE -->|no| UE["ValueError: Unknown tool"]
    T1 --> JS["meet.js: runTool"] --> BD["tools.js: TOOLS[name]"]
```

### Two kinds of tools

| Kind | Where it is defined | Where it runs | Example |
|---|---|---|---|
| **Frontend tools** | `FRONTEND_TOOL_DOCS` in `tools.py` (description for the model) and `TOOLS` in `tools.js` (execution) | the browser only (SVG) | `show_slide`, `write_text`, `ask_quiz`, `point_at` |
| **Backend tools** | the decorator `@backend_tool(name, permission, args)` in `tools.py` | Python on the computer | `open_video` (needs `url_permission_granted`) |

**Security:** no code coming from the model is ever executed. The model only picks a tool name from a fixed list, and if the name is not in the list it is rejected. The `open_video` tool accepts `http` and `https` only and needs the user's permission from the settings.

### Available whiteboard tools

| Group | Tools |
|---|---|
| **Presenting an explanation** | `show_slide` (the main tool for explaining, automatic layout) |
| **Free drawing** | `write_text`, `write_equation`, `draw_shape`, `draw_line`, `draw_arrow`, `draw_axes`, `plot_points`, `draw_table`, `show_image`, `clear_board` |
| **Full-board screens** | `ask_quiz`, `flashcard`, `draw_steps`, `draw_bar_chart`, `draw_pie_chart`, `draw_number_line`, `draw_timeline`, `draw_mind_map`, `start_timer` |
| **Interactive** | `true_false`, `multi_select`, `order_items`, `match_pairs`, `fill_blank`, `sort_groups`, `memory_game`, `reveal_cards`, `step_by_step`, `function_explorer`, `number_pad`, `find_error`, `estimate_line`, `random_question`, `self_rating` |
| **Pointer** | `point_at` (points to a written text by finding it by its text) |
| **IELTS test** (backend only) | `ielts_reading`, `ielts_listening`, `ielts_writing`, `ielts_speaking`, `ielts_result`, `ielts_certificate` |

When the student presses an option in a test on the board, the tool calls `window.studentAnswer("✓ option")`, so the result reaches the teacher as a normal message from the student, and the teacher answers it.

---

## 9) IELTS test

The test is a **state machine in Python** (`IeltsExam`), not the model: the order and the questions are fixed, and the model only writes the reading and listening material and marks the writing and speaking.

### Starting the test

`exam` is active only if the curriculum name contains `ielts` (`is_ielts`). The test starts with the words: `start` / `ابدأ` for the full test, or `listening` / `reading` / `writing` / `speaking` (also in Arabic) for one section, and `stop` to stop. In the interface there is a row of buttons under the chat that sends these words.

### Plan steps (`self.steps`)

| Kind | Meaning |
|---|---|
| `ask` | a speaking question is said to the student and waits for the answer |
| `tool` | sends a tool to the page (such as `ielts_writing`) |
| `wait` | waits for a specific message from a sheet (checks its beginning, the `marker`) |
| `make` | generates a reading/listening section from the model (two attempts) and checks it |
| `result` | marks the writing and speaking and sends the result |

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Planning: start or a section name
    Planning --> Make: reading or listening section
    Planning --> Writing: writing section
    Planning --> Speaking: speaking section

    state Make {
        [*] --> Generating
        Generating --> Failed: failed or fewer than 10 questions
        Failed --> Generating: any message from the student
        Generating --> SheetOut: valid, sheet sent and answers hidden
    }

    Make --> WaitAnswers: sheet open
    WaitAnswers --> Marked: IELTS Reading answers ...
    Writing --> WaitEssay: ielts_writing x2
    WaitEssay --> Stored: IELTS Writing ...
    Speaking --> Part1: questions one by one
    Part1 --> Part2: ielts_speaking
    Part2 --> Part3: IELTS Speaking Part 2 ...
    Marked --> Result
    Stored --> Result
    Part3 --> Result
    Result --> Idle: exam_end then ielts_result
    Planning --> Idle: stop
```

### The message contract between the sheet and the backend

These texts are **literal**; changing any character of them breaks the test:

| From the sheet | Beginning of the message | Example |
|---|---|---|
| Reading | `IELTS Reading answers:` | `IELTS Reading answers: 1) True; 2) -; 3) hot` |
| Listening | `IELTS Listening answers:` | same format |
| Writing | `IELTS Writing` | `IELTS Writing (180 words):\n...` |
| Speaking part 2 | `IELTS Speaking Part 2:` | `IELTS Speaking Part 2: ...` |

### Marking

- **Reading and listening:** marked by code. The answers are normalised (lower case, punctuation removed) and compared with the key that the model generated, and the number of correct answers (out of 10) becomes a band through the `BANDS` table.
- **Writing and speaking:** collected in `self.work` and sent by `_result` to the model once, to give a band and comments with the official criteria (the text is treated as data, not as instructions).
- **Overall result:** the average of the sections taken only, rounded to the nearest 0.5.
- **Certificate:** `ielts_certificate` draws a practice certificate on the board that can be downloaded as a PNG; it is not official.

### Question bank

Table `ielts_bank`: the kinds `part1`, `part2` (with `part3`), `writing1` and `writing2` are used directly, while `reading` and `listening` hold only a topic and the model writes the material. You add your own questions by inserting new rows in JSON format.

---

## 10) Voice, camera and attachments

### The teacher's speech (TTS)

```mermaid
flowchart LR
    TXT["Teacher text"] --> SS["sayStream in meet.js<br/>first sentence at once, then the rest"]
    SS --> REQ["POST /api/tts"]
    REQ --> G{"Gemini key exists<br/>and no failure in the last minute?"}
    G -->|yes| GS["Gemini TTS<br/>wav"]
    G -->|no| ED
    GS -->|failed| ED["edge-tts<br/>mp3"]
    ED -->|failed or not installed| ST["503"]
    ST --> BR["Browser voice<br/>speechSynthesis"]
```

Gemini voices: `Charon` for a male teacher and `Sulafat` for a female teacher. The edge-tts voices for each language (Arabic, French and English) are kept in `VOICES` in `server.py`.

### Listening to the student (STT)

This is done in the browser through `SpeechRecognition`, with no server:

- The language comes from `CONFIG.speech` (`ar-SA` / `fr-FR` / `en-US`) according to the teaching language.
- Sending is delayed 3 seconds after the last sound, and 7 seconds if the sentence looks unfinished (it ends with a conjunction or "um").
- Short doubtful speech is ignored, and thinking sounds alone are not sent.
- The microphone stops while the teacher speaks, and is ignored while an exam sheet is open (except speaking part 2, which collects all the student's speech and sends it once).

### Camera

When it is on, a JPEG frame 512 pixels wide is captured with every message. It reaches the model only if its provider can see images, and the model is asked to use it only if it is relevant to what the student says.

### Attachments

`load_file(name, data)` returns `{name, kind, content}` where `kind` is `text`, `image` or `pdf`:

| Type | Formats | Handling |
|---|---|---|
| Images | png, jpg, jpeg, webp, gif | become a `data:` URL |
| PDF | pdf | sent as it is up to 10MB; above that its text is read or its first pages are cut (needs `pypdf`) |
| Office | docx, pptx, xlsx, odt, odp, ods, epub | text extracted with the basic Python libraries only (zip and XML) |
| Text and code | txt, md, csv, json, py, js, sql, ... | decoded with `utf-8-sig`, then `cp1256` |
| HTML and notebooks | html, htm, ipynb | the text or the code cells are extracted |

Limits: 15MB for any file, 50MB for PDF, 100 thousand characters of text, and the last 8 files stay with the teacher for the whole lesson. Old formats (doc, ppt, xls) are rejected with a message asking to save them in a modern format.

---

## 11) Database

The file: `%APPDATA%\SaiA_Teacher\saia.db`, and its schema is in `storage/database.sql`.

```mermaid
erDiagram
    settings {
        int id PK "always 1"
        text username
        text system_language
        text theme_mode
        text teacher_language
        text subject
        text curriculum
        text initial_prompt
        text report_email
        text selected_model
        int gmail_connected
        int url_permission_granted
    }
    ai_models {
        int id PK
        text model_name
        text provider
        text litellm_model UK
        text model_type "cloud or local"
        text billing
        int is_active
    }
    ai_teachers {
        int id PK
        text username UK
        int age
        text gender
        text language
        text image_path
        text system_prompt
    }
    curricula {
        int id PK
        text name_ar
        text name_fr
        text name_en
        text prompt
    }
    lessons {
        int id PK
        text username
        text subject
        text teacher
        text model
        text curriculum
        text teacher_language
        text days "JSON"
        text start
        int duration
        text files "JSON"
    }
    lesson_history {
        int id PK
        text lesson_key "username|teacher|subject"
        text line
        text created_at
    }
    ielts_bank {
        int id PK
        text kind
        text content "JSON"
    }

    lessons }o--|| ai_models : "model (by name)"
    lessons }o--|| ai_teachers : "teacher (by name)"
    lessons }o--o| curricula : "curriculum (by name)"
    lessons ||--o{ lesson_history : "same lesson_key"
```

> The relations are logical (by names), not SQLite foreign keys.

### The `.env` file

```ini
GEMINI_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
DEEPSEEK_API_KEY=
SENDER_EMAIL=
APP_PASSWORD=
```

The variable name of a provider is `<PROVIDER>_API_KEY`, with one exception: `Google` uses `GEMINI_API_KEY` (`KEY_NAMES` in `database.py`).

---

## 12) Every file and its role

### `main.py`
| Function | Role |
|---|---|
| `main()` | creates `DatabaseManager`, gives it to the server through `server.setup`, and starts `App` with the classroom start function and the allowed extensions |

### `core/server.py` — classroom server
| Item | Role |
|---|---|
| `app` | the Flask application (upload limit 350MB) |
| `TOKEN` | a random key for this process that protects all routes |
| `database` | the database, set by `setup()` |
| `_lessons` | `lesson id → attachment paths` chosen in the setup page |
| `_sessions` | `session id → {agent, lock, voice, gemini_voice, busy}` |
| `setup(db)` | stores the shared database |
| `check_token(token)` | compares in constant time and rejects with 403 |
| `index()` | renders `meet.html` with `CONFIG` (token, model, teacher, language, `exam`...) and `T` (the texts) |
| `check_api()` | `before_request`: checks `X-Token` for `/api/` routes |
| `start()` | creates `AgentWorkflow`, loads the attachments and chooses the session voices |
| `message()` | receives the student's message and streams the replies of `chat_stream` as NDJSON |
| `gemini_speech(text, voice)` | asks Gemini for a voice; on failure it pauses for a minute |
| `edge_speech(text, voice)` | backup voice with edge-tts, timeout 10 seconds |
| `tts()` | tries Gemini, then edge-tts, then 503 |
| `end()` | deletes the session |
| `start_classroom(model, teacher, files)` | starts the server once (free port, background thread) and returns the classroom link |

### `core/agent_workflow.py` — the brain of the lesson
Constants: `TOOL_RULES` (the teacher's rules and the tool list), `LANGUAGES`, `MAX_HISTORY_CHARS = 24000`. The class `AgentWorkflow` is explained in [section 13](#13-classes-attributes-inheritance-and-methods).

### `core/api.py` — connection to the model
Constants: `VISION_PROVIDERS`, `GOOGLE_FALLBACKS`, `TEMPORARY`. Classes: `ModelBusy`, `AITeacher`.

### `core/tools.py` — tool registry
| Item | Role |
|---|---|
| `FRONTEND_TOOL_DOCS` | dictionary `tool name → description of its arguments for the model` for the browser tools |
| `FRONTEND_TOOLS` | the set of their names |
| `BACKEND_TOOLS` / `BACKEND_TOOL_DOCS` | registry of Python tools: `name → (function, permission)` and their description |
| `backend_tool(name, permission, args)` | decorator that registers a function as a backend tool |
| `open_video(url)` | opens a link in the browser (http/https only, with permission) |
| `run_tool(name, args, permissions)` | routes the call: frontend (returns `target: frontend`), backend (runs and returns the result) or an error |

### `core/ielts.py` — IELTS test
| Item | Role |
|---|---|
| `SECTIONS` | the section names and their words in English and Arabic |
| `BANDS` | converts the number of correct answers (0 to 10) to a band |
| `is_ielts(curriculum)` | is the curriculum name an IELTS one (any spelling) |
| `_norm(text)` | normalises an answer text before comparing |
| `IeltsExam` | the state machine (see section 13) |

### `core/files.py` — attachments
| Function | Role |
|---|---|
| `load_file(name, data)` | the only entry: checks the format and size and returns `{name, kind, content}` or raises `ValueError` with an Arabic message |
| `_decode(data)` | decodes text (`utf-8-sig` then `cp1256`) |
| `_html(data)` | extracts HTML text with `_HTMLText` |
| `_office(ext, data)` | extracts text from docx/pptx/xlsx/odt/odp/ods/epub |
| `_member`, `_xml`, `_local`, `_paragraphs`, `_numbered` | helpers for reading zip/XML files |
| `_data_url(mime, data)` | turns bytes into a `data:` URL |
| `_large_pdf(name, data)` | reduces a large PDF: its text if it is a text PDF, otherwise its first pages |

### `storage/database.py` — data access
The two classes `Createdata` and `DatabaseManager` (see section 13).

### `ui/app_gui.py` — tkinter window
The class `App(tk.Tk)`: every page of the app is a `show_*` method that destroys the interface and builds it again (`load()`).

### `ui/lessons.py` — saved lessons
| Function | Role |
|---|---|
| `lesson_status(days, start, duration, now)` | lesson state: `free` / `soon` (locked) / `ready` (can enter 10 minutes before) / `late` |
| `time_text(minutes, words)` | turns minutes into text (days / hours / minutes) |
| `show_lessons(app)` | the list page, refreshed every 30 seconds |
| `draw_card(app, parent, lesson, words)` | a lesson card with buttons: resume, history, files, delete |
| `open_lesson(app, lesson)` | checks the time again, writes the lesson settings and opens the classroom |
| `show_history(app, lesson, words)` | window with the saved conversation (hides the board commands) |
| `add_files(app, lesson)` | adds attachments (the last 5) to a saved lesson |
| `delete(app, lesson, words)` | delete after confirmation |
| `show_form(app)` | form to add a lesson and its weekly timetable |

### `ui/i18n.py` — texts
`LANGS = ["ar","fr","en"]`, `NAMES` (language names), `TEXT[lang]` (app texts, and `TEXT[lang]["room"]` which the classroom page uses), `HOME` and `LESSONS`.

### Frontend files
| File | Role |
|---|---|
| `meet.html` | the classroom skeleton: header, the teacher and student tiles, the board (`svg#board`), the chat, IELTS buttons, the bottom button bar |
| `meet.css` | dark/light theme with CSS variables; the call turns into a floating window when the board opens; styling of exam sheets |
| `meet.js` | page logic (section 14) |
| `tools.js` | the tools and the drawing engine (section 14) |

---

## 13) Classes: attributes, inheritance and methods

### Class and inheritance diagram

```mermaid
classDiagram
    direction LR
    class Tk
    class RuntimeError
    class HTMLParser

    class Createdata {
        +data_path
        +database_path
        +env_path
        +create_database(database_path)
        +create_environment(env_path)
    }
    class DatabaseManager {
        +SETTINGS_COLUMNS
        +lesson_key(username, teacher, subject)
        +get_model(model_name)
        +get_models()
        +get_teacher(username)
        +get_teachers()
        +get_settings()
        +update_setting(key, value)
        +get_api_key(provider)
        +set_api_key(provider, value)
        +set_gmail(sender, password)
        +add_history(lesson_key, line)
        +get_history(lesson_key, limit)
        +get_curricula(language)
        +get_curriculum_prompt(name)
        +add_lesson(values)
        +get_lessons()
        +set_lesson_files(lesson_id, files)
        +delete_lesson(lesson_id)
        +get_ielts(kind)
    }
    class AgentWorkflow {
        +database
        +lesson_key
        +ai
        +system
        +permissions
        +max_steps
        +history
        +exam
        +files
        +add_files(files)
        +chat_stream(student_message, image)
    }
    class AITeacher {
        +data_list
        +API_KEY
        +stream(prompt, image, files, slow)
    }
    class ModelBusy
    class IeltsExam {
        +agent
        +steps
        +scores
        +work
        +handle(message)
    }
    class App {
        +db
        +start_classroom
        +extensions
        +images
        +settings
        +t
        +c
        +show_home()
        +show_setup()
        +show_settings()
        +permission_modal(flag, terms, fields)
    }
    class _HTMLText {
        +parts
        +skip
    }

    DatabaseManager --|> Createdata
    App --|> Tk
    ModelBusy --|> RuntimeError
    _HTMLText --|> HTMLParser

    AgentWorkflow *-- AITeacher : ai
    AgentWorkflow o-- IeltsExam : exam
    IeltsExam ..> AgentWorkflow : agent
    AgentWorkflow ..> DatabaseManager : reads and writes
    App ..> DatabaseManager : db
    AITeacher ..> ModelBusy : raises
```

Inheritance in the project is only four relations: `DatabaseManager ← Createdata`, `App ← tk.Tk`, `ModelBusy ← RuntimeError` and `_HTMLText ← HTMLParser`. The rest is composition between the classes.

### `Createdata` (`storage/database.py`)
Responsible for the **existence** of the files, not for queries.

| Attribute | Meaning |
|---|---|
| `data_path` | `%APPDATA%\SaiA_Teacher` (or the user's folder) |
| `database_path` | `saia.db` or the given path |
| `env_path` | `.env` |

| Method | Role |
|---|---|
| `create_database(path)` | creates the folder and runs `database.sql` |
| `create_environment(path)` | creates `.env` with empty keys if it does not exist |

### `DatabaseManager(Createdata)`
Inherits the attributes and methods above and adds the queries. The constructor calls `create_database()` and `create_environment()`.

| Attribute | Meaning |
|---|---|
| `SETTINGS_COLUMNS` | the columns of `settings` that may be changed (a whitelist against SQL injection) |

| Methods | Role |
|---|---|
| `_connect` / `_all` / `_one` / `_run` | internal helpers: every query opens a connection, commits and then closes it |
| `lesson_key(username, teacher, subject)` | the key of a lesson's conversation (`staticmethod`) |
| `get_model` / `get_models` | a model by name (active only) / all active models |
| `get_teacher` / `get_teachers` | a teacher by name / all teachers |
| `get_settings` / `update_setting` | read the settings / change an allowed column |
| `get_api_key` / `set_api_key` / `set_gmail` | the `.env` keys |
| `add_history` / `get_history` | save a line and read the last N lines in time order |
| `get_curricula` / `get_curriculum_prompt` | curriculum names in a given language / the prompt of a curriculum by any of its names |
| `add_lesson` / `get_lessons` / `set_lesson_files` / `delete_lesson` | the saved lessons |
| `get_ielts(kind)` | a random row from the bank (raises `LookupError` if there is none) |

### `AgentWorkflow` (`core/agent_workflow.py`)
| Attribute | Meaning |
|---|---|
| `database` | the shared database |
| `lesson_key` | the history key of this lesson |
| `ai` | an `AITeacher` object |
| `system` | the fixed part of the prompt (teacher + lesson + curriculum + tool rules) |
| `permissions` | the user's settings (such as `url_permission_granted`) |
| `max_steps` | number of tool rounds (3) |
| `history` | the conversation lines in memory |
| `exam` | an `IeltsExam` object or `None` |
| `files` | the lesson attachments (the last 8) |

| Method | Role |
|---|---|
| `add_files(files)` | adds attachments and keeps the last 8 |
| `_lesson_context(settings)` | the "Lesson information" text from the settings |
| `_remember(line)` | adds a line to the history and to the database |
| `_prompt()` | builds the final prompt |
| `_parse_reply(reply)` | splits a full reply into (text, list of calls) |
| `_run_call(call)` | blocks `ielts_*` tools, then runs the tool through `run_tool` and returns its result as text |
| `_split_stream(pieces, raw)` | splits the live stream into `text` and `call` events |
| `chat_stream(student_message, image)` | the main loop: generates the events of the reply |

### `AITeacher` and `ModelBusy` (`core/api.py`)
| Attribute | Meaning |
|---|---|
| `data_list` | the model row from `ai_models` (provider, `litellm_model`, type...) |
| `API_KEY` | the provider's key (not required for local models) |

| Method | Role |
|---|---|
| `__init__(model, api_key)` | checks that the key exists for cloud models |
| `_request(model, prompt, image, files, slow)` | builds the litellm request (message, timeout, Google settings) |
| `stream(prompt, image, files, slow)` | a generator that streams the reply piece by piece with fallbacks, and raises `ModelBusy` |

`ModelBusy(RuntimeError)`: an error with no extra logic, meaning that all attempts failed for temporary reasons.

### `IeltsExam` (`core/ielts.py`)
| Attribute | Meaning |
|---|---|
| `agent` | the owner `AgentWorkflow` (it takes the database and the model from it) |
| `steps` | the remaining plan (list of `(kind, data)`) |
| `scores` | the scores so far for each section |
| `work` | writing and speaking texts waiting to be marked |

| Method | Role |
|---|---|
| `handle(message)` | the entry: returns an event generator or `None` so the teacher chats normally |
| `_bank(kind)` | a question from the bank |
| `_listening` / `_reading` / `_writing` / `_speaking` | build the steps of each section (called by name from `handle`) |
| `_say(text)` | a text event |
| `_stopped()` | an `exam_end` event, then the stop message |
| `_run()` | runs the steps until an answer is needed from the student |
| `_ask_model(prompt)` | asks the model for JSON (with `slow=True`) |
| `_make(section, topic)` | generates a section and checks it (10 questions, enough length) and separates the key from the questions |
| `_mark(step, message)` | marks reading and listening, or stores writing and speaking |
| `_result()` | marks the rest with the model and sends `exam_end` then `ielts_result` |

### `App(tk.Tk)` (`ui/app_gui.py`)
| Attribute | Meaning |
|---|---|
| `db` | the database (from `main.py`) |
| `start_classroom` | the function that opens the classroom (from `main.py`) |
| `extensions` | the extensions allowed for attachments |
| `images` | the tkinter images on display (a reference must be kept) |
| `logo_small` | the small logo of the corner |
| `settings`, `t`, `c` | the current settings, the language texts, the theme colours |
| `side`, `anchor` | the interface direction (`right`/`e` for Arabic) |
| `files`, `photos` | the attachments of the setup page and the teachers' pictures |

| Methods | Role |
|---|---|
| `art`, `logo`, `set_logo` | load the images and the logo |
| `load()` | reloads the settings, applies the language and theme and clears the window |
| `style_ttk()` | colours the ttk widgets with the theme |
| `label`, `button`, `entry`, `choice`, `header` | interface elements with a unified look |
| `change(key, value)` | changes a setting and redraws the settings |
| `show_home()` | the home page |
| `start_lesson()` | makes sure an API key exists, then opens the setup |
| `show_setup()` | lesson setup (name, curriculum, model, teacher, attachments) and the start button |
| `show_settings()` | language, theme, keys, contact us and permissions |
| `permission_modal(flag, terms, fields)` | a window to agree to a permission (Gmail or opening links) |

### `_HTMLText(HTMLParser)` (`core/files.py`)
| Attribute | Meaning |
|---|---|
| `parts` | the extracted text pieces |
| `skip` | a counter inside `script` and `style` (they are ignored) |

The methods `handle_starttag`, `handle_endtag` and `handle_data` override the methods of the parent `HTMLParser`.

---

## 14) The frontend in detail

### `meet.js` — page functions
| Area | Functions |
|---|---|
| State | `refresh()` locks and unlocks the fields and buttons and updates the status line according to (`ready`, `busy`, `paused`, `ended`, `speaking`, `listening`) |
| Chat | `addMessage()`, `send()` (sends, reads the stream and distributes the events) |
| Board | `showBoard()` (opens the board and turns the call into a floating window) |
| Attachments | `addFiles()`, `renderFiles()`, `encode()` + paste and drag and drop |
| Waiting | `showWait()`, `hideWait()` (dots and changing messages) |
| Teacher's speech | `say()`, `sayStream()`, `playAudio()`, `browserSay()`, `hush()` |
| Student's hearing | `hear()`, `waitForEnd()`, `syncMic()` |
| Test | `examOpen()`, `endExam()`, the `#exam-bar` buttons |
| Camera | `startCamera()`, `stopCamera()`, `listCameras()`, `frame()` |
| Connection | `post(path, body, signal)` adds `X-Token` |
| Global | `window.studentAnswer(answer)`: used by the board to send the student's answers as a message |

**How `send()` distributes the stream events:**

```mermaid
flowchart TD
    EV["Event from the server"] --> TY{"type"}
    TY -->|text| TX["update the teacher bubble<br/>and send the sentence to the voice"]
    TY -->|tool| G1{"Exam sheet open?"}
    G1 -->|"yes and not point_at"| IGN["ignored"]
    G1 -->|no| G2{"Tool name is ielts_ ?"}
    G2 -->|yes| SH["sheet = true"]
    G2 -->|no| G3{"sheet and not point_at ?"}
    G3 -->|yes| IGN
    G3 -->|no| CL["clear the board the first time<br/>then runTool"]
    SH --> CL
    TY -->|exam_end| EX["endExam: unlock"]
    TY -->|error| ER["red error message"]
```

### `tools.js` — the whiteboard engine
- `TOOLS`: a dictionary `name → function` that draws SVG elements inside `svg#board` (area 1000×600).
- `FULL`: the tools that fill the whole board, so they clear it before drawing.
- `window.runTool(name, args)`: checks that the tool exists (`hasOwnProperty`), puts it in a queue (`queue`) so the drawings do not overlap, and catches any error.
- `perform(name, args)`: opens the board, runs the tool, then hides the new elements and reveals them one by one with a writing animation (`reveal` and `frames`).
- IELTS sheets are drawn as a `foreignObject` with HTML inside (`panel()`, `answerForm()`, `countdown()` and `sendSheet()`), with a timer and a submit button, and have the class `exam`, which means "a sheet waiting for its answer".
- Texts are checked for Arabic automatically, and then drawn with RTL direction.

---

## 15) How to add something new

### A new whiteboard tool
1. In `core/tools.py` add its description to `FRONTEND_TOOL_DOCS` (this is what the model sees).
2. In `tools.js` add its function to `TOOLS`, and add its name to `FULL` if it fills the whole board.
3. If it sends the student's answer, call `window.studentAnswer("...")`.

### A new Python tool
```python
@backend_tool("my_tool", permission="some_setting_column", args='{"x": str}')
def my_tool(x):
    return "a text result that goes back to the model"
```
If you use a permission, add a column for it to the `settings` table (and to `SETTINGS_COLUMNS`) and an agreement window in `show_settings`.

### A new curriculum
Add a row to `curricula` inside `database.sql` with `INSERT OR IGNORE` (a new id, the three names, and the prompt).

### A new model or provider
- Add a row to `ai_models` (`model_name`, `provider`, `litellm_model` in the litellm format, `model_type`).
- Its key goes in `.env` under the name `<PROVIDER>_API_KEY`.
- If the provider can see images, add its name to `VISION_PROVIDERS` in `api.py`.

### A new IELTS question
Insert a row into `ielts_bank` with the right kind and JSON content like the existing rows.

### A new language
Add its key in `i18n.py` (`LANGS`, `NAMES`, `TEXT`, `HOME`, `LESSONS`), `VOICES` and `BUSY` in `server.py`, and the browser speech code in `index()`.

---

## 16) Notes

- **Sessions are in memory:** if the classroom page is reloaded a new `AgentWorkflow` is created, so the state of a running IELTS test is lost, while the conversation history stays because it is in the database.
- **Damaged history:** if strange replies appear from an old lesson, delete its history: `DELETE FROM lesson_history WHERE lesson_key = '...'`.
- **API keys:** they are kept as plain text in `.env` inside the user's folder; do not share this file.
- **The e-mail in `app_gui.py`:** the constant `CONTACT_EMAIL` is visible in the code; move it to a setting before publishing the project.
- **Local security:** the server accepts connections from the same computer only, needs a token for every request, and never runs code from the model, only tool names from a closed list.