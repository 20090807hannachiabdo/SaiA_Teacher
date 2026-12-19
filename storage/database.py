import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import dotenv_values, set_key

# Env variable name per provider (default: <PROVIDER>_API_KEY)
KEY_NAMES = {"Google": "GEMINI_API_KEY"}


class Createdata:
    def __init__(self, database_path=None):
        self.data_path = Path(os.getenv("APPDATA", Path.home())) / "SaiA_Teacher"
        self.database_path = Path(database_path or self.data_path / "saia.db")
        self.env_path = self.data_path / ".env"

    def create_database(self, database_path=None):
        database_path = Path(
            database_path or self.database_path
        )

        database_path.parent.mkdir(parents=True, exist_ok=True)

        sql_path = Path(__file__).parent / "database.sql"

        if not sql_path.exists():
            raise FileNotFoundError(f"SQL file not found: {sql_path}")

        with sqlite3.connect(database_path) as conn:
            conn.executescript(
                sql_path.read_text(encoding="utf-8")
            )

        return database_path

    def create_environment(self, env_path=None):
        env_path = Path(
            env_path or self.env_path
        )

        env_path.parent.mkdir(parents=True, exist_ok=True)

        if not env_path.exists():
            env_path.write_text(
                "GEMINI_API_KEY=\n"
                "OPENAI_API_KEY=\n"
                "ANTHROPIC_API_KEY=\n"
                "DEEPSEEK_API_KEY=\n"
                "SENDER_EMAIL=\n"
                "APP_PASSWORD=\n",
                encoding="utf-8"
            )

        return env_path


class DatabaseManager(Createdata):

    # Columns of the settings table that can be updated
    SETTINGS_COLUMNS = {
        "username", "system_language", "theme_mode", "teacher_language",
        "subject", "curriculum", "initial_prompt", "report_email",
        "selected_model", "gmail_connected", "url_permission_granted",
    }

    def __init__(self, database_path=None):
        super().__init__(database_path)

        self.create_database()
        self.create_environment()

    # ---------- helpers: every query opens, commits and closes its own connection ----------
    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:  # commit or roll back
                yield conn
        finally:
            conn.close()

    def _all(self, sql, params=()):
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def _one(self, sql, params=()):
        with self._connect() as conn:
            row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _run(self, sql, params=()):
        with self._connect() as conn:
            conn.execute(sql, params)

    @staticmethod
    def lesson_key(username, teacher, subject):
        """The key that saves the conversation of one lesson."""
        return "|".join(str(part or "") for part in (username, teacher, subject))

    # ---------- models, teachers, settings ----------
    def get_model(self, model_name):
        return self._one(
            "SELECT * FROM ai_models WHERE model_name = ? AND is_active = 1 LIMIT 1",
            (model_name,)
        )

    def get_models(self):
        return self._all("SELECT * FROM ai_models WHERE is_active = 1")

    def get_teacher(self, username):
        return self._one("SELECT * FROM ai_teachers WHERE username = ? LIMIT 1", (username,))

    def get_teachers(self):
        return self._all("SELECT * FROM ai_teachers")

    def get_settings(self):
        return self._one("SELECT * FROM settings WHERE id = 1") or {}

    def update_setting(self, key, value):
        if key not in self.SETTINGS_COLUMNS:
            raise ValueError(f"Unknown setting: {key}")
        self._run(f"UPDATE settings SET {key} = ? WHERE id = 1", (value,))

    # ---------- API keys and Gmail (.env file) ----------
    def get_api_key(self, provider):
        name = KEY_NAMES.get(provider, f"{provider.upper()}_API_KEY")
        return dotenv_values(self.env_path).get(name)

    def set_api_key(self, provider, value):
        name = KEY_NAMES.get(provider, f"{provider.upper()}_API_KEY")
        set_key(self.env_path, name, value)

    def set_gmail(self, sender, password):
        set_key(self.env_path, "SENDER_EMAIL", sender)
        set_key(self.env_path, "APP_PASSWORD", password)

    # ---------- conversation history ----------
    def add_history(self, lesson_key, line):
        self._run("INSERT INTO lesson_history (lesson_key, line) VALUES (?, ?)", (lesson_key, line))

    def get_history(self, lesson_key, limit=30):
        rows = self._all(
            "SELECT line FROM lesson_history WHERE lesson_key = ? ORDER BY id DESC LIMIT ?",
            (lesson_key, limit)
        )
        return [row["line"] for row in reversed(rows)]

    # ---------- curricula ----------
    def get_curricula(self, language="en"):
        column = language if language in ("ar", "fr", "en") else "en"
        rows = self._all(f"SELECT name_{column} AS name FROM curricula ORDER BY id")
        return [row["name"] for row in rows]

    def get_curriculum_prompt(self, name):
        row = self._one("SELECT prompt FROM curricula WHERE ? IN (name_ar, name_fr, name_en)", (name,))
        return row["prompt"] if row else ""

    # ---------- saved lessons ----------
    def add_lesson(self, values):
        self._run(
            "INSERT INTO lessons (username, subject, teacher, model, curriculum, "
            "teacher_language, days, start, duration, files) VALUES (?,?,?,?,?,?,?,?,?,?)",
            values
        )

    def get_lessons(self):
        return self._all("SELECT * FROM lessons ORDER BY start, id")

    def set_lesson_files(self, lesson_id, files):
        self._run("UPDATE lessons SET files = ? WHERE id = ?", (files, lesson_id))

    def delete_lesson(self, lesson_id):
        self._run("DELETE FROM lessons WHERE id = ?", (lesson_id,))

    # ---------- IELTS question bank ----------
    def get_ielts(self, kind):
        row = self._one("SELECT content FROM ielts_bank WHERE kind = ? ORDER BY RANDOM() LIMIT 1", (kind,))
        if row is None:
            raise LookupError(f"No IELTS questions of kind: {kind}")
        return json.loads(row["content"])