"""The only place that knows every part: it creates the database once and connects the parts."""
from core import server
from core.files import ALLOWED_EXTENSIONS
from storage.database import DatabaseManager
from ui.app_gui import App


def main():
    database = DatabaseManager()   # creates saia.db and .env if they do not exist
    server.setup(database)         # the classroom server uses this same database
    App(database, server.start_classroom, ALLOWED_EXTENSIONS).mainloop()


if __name__ == "__main__":
    main()