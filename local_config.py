"""Local configuration. Shell variables take precedence over .env."""
from getpass import getpass
import os
from pathlib import Path

from dotenv import load_dotenv, set_key

ENV = Path(__file__).resolve().with_name(".env")


def api_key():
    load_dotenv(ENV, override=False)
    return os.getenv("GEMINI_API_KEY") or getpass("Gemini API key (hidden): ").strip()


if __name__ == "__main__":
    key = getpass("Gemini API key (hidden): ").strip()
    if not key:
        raise SystemExit("No key entered")
    ENV.touch(mode=0o600, exist_ok=True)
    ENV.chmod(0o600)
    set_key(str(ENV), "GEMINI_API_KEY", key)
    ENV.chmod(0o600)
    print("Saved to .env")
