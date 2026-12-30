import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    # Load .env for local development (no-op if file absent or dotenv not installed).
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
