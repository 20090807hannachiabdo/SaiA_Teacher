import json
import os
import sqlite3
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

    def get_model(self, model_name):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row

            result = conn.execute(
                """
                SELECT *
                FROM ai_models
                WHERE model_name = ?
                AND is_active = 1
                LIMIT 1
                """,
                (model_name,)
            ).fetchone()

        return dict(result) if result else None

    def get_teacher(self, username):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row

            result = conn.execute(
                "SELECT * FROM ai_teachers WHERE username = ? LIMIT 1",
                (username,)
            ).fetchone()

        return dict(result) if result else None

    def get_settings(self):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row

            result = conn.execute(
                "SELECT * FROM settings WHERE id = 1"
            ).fetchone()

        return dict(result) if result else {}

    def update_setting(self, key, value):
        if key not in self.SETTINGS_COLUMNS:
            raise ValueError(f"Unknown setting: {key}")

        with sqlite3.connect(self.database_path) as conn:
            conn.execute(
                f"UPDATE settings SET {key} = ? WHERE id = 1",
                (value,)
            )

    def get_api_key(self, provider):
        name = KEY_NAMES.get(provider, f"{provider.upper()}_API_KEY")
        return dotenv_values(self.env_path).get(name)

    def set_api_key(self, provider, value):
        name = KEY_NAMES.get(provider, f"{provider.upper()}_API_KEY")
        set_key(self.env_path, name, value)

    def get_models(self):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                "SELECT m.*, t.tier FROM ai_models m "
                "LEFT JOIN model_tiers t ON t.litellm_model = m.litellm_model "
                "WHERE m.is_active = 1 "
                "ORDER BY m.provider, CASE t.tier WHEN 'premium' THEN 0 WHEN 'balanced' THEN 1 "
                "WHEN 'fast' THEN 2 ELSE 3 END, m.id"
            ).fetchall()

        return [dict(row) for row in rows]

    def set_gmail(self, sender, password):
        set_key(self.env_path, "SENDER_EMAIL", sender)
        set_key(self.env_path, "APP_PASSWORD", password)

    @staticmethod
    def lesson_key(username, teacher, subject):
        """The key that keeps one lesson memory per student, teacher and subject."""
        return "|".join(str(part or "") for part in (username, teacher, subject))

    def add_history(self, lesson_key, line):
        with sqlite3.connect(self.database_path) as conn:
            conn.execute(
                "INSERT INTO lesson_history (lesson_key, line) VALUES (?, ?)",
                (lesson_key, line)
            )

    def get_history(self, lesson_key, limit=30):
        with sqlite3.connect(self.database_path) as conn:
            rows = conn.execute(
                "SELECT line FROM lesson_history WHERE lesson_key = ? "
                "ORDER BY id DESC LIMIT ?",
                (lesson_key, limit)
            ).fetchall()

        return [row[0] for row in reversed(rows)]

    def get_curricula(self, language="en"):
        column = language if language in ("ar", "fr", "en") else "en"

        with sqlite3.connect(self.database_path) as conn:
            rows = conn.execute(
                f"SELECT name_{column} FROM curricula ORDER BY id"
            ).fetchall()

        return [row[0] for row in rows]

    def get_curriculum_prompt(self, name):
        with sqlite3.connect(self.database_path) as conn:
            row = conn.execute(
                "SELECT prompt FROM curricula WHERE ? IN (name_ar, name_fr, name_en)",
                (name,)
            ).fetchone()

        return row[0] if row else ""

    def add_lesson(self, values):
        with sqlite3.connect(self.database_path) as conn:
            conn.execute(
                "INSERT INTO lessons (username, subject, teacher, model, curriculum, "
                "teacher_language, days, start, duration, files) VALUES (?,?,?,?,?,?,?,?,?,?)",
                values
            )

    def get_lessons(self):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM lessons ORDER BY start, id").fetchall()

        return [dict(row) for row in rows]

    def set_lesson_files(self, lesson_id, files):
        with sqlite3.connect(self.database_path) as conn:
            conn.execute("UPDATE lessons SET files = ? WHERE id = ?", (files, lesson_id))

    def delete_lesson(self, lesson_id):
        with sqlite3.connect(self.database_path) as conn:
            conn.execute("DELETE FROM lessons WHERE id = ?", (lesson_id,))

    def get_ielts(self, kind):
        with sqlite3.connect(self.database_path) as conn:
            row = conn.execute(
                "SELECT content FROM ielts_bank WHERE kind = ? ORDER BY RANDOM() LIMIT 1",
                (kind,)
            ).fetchone()

        return json.loads(row[0])

    def get_teachers(self):
        with sqlite3.connect(self.database_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("SELECT * FROM ai_teachers").fetchall()

        return [dict(row) for row in rows]
