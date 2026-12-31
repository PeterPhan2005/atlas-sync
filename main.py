"""Run one incremental sync against an existing Gemini File Search store."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from google import genai
from google.genai import errors

from converter import export_articles
from local_config import api_key
from scraper import fetch_articles
from uploader import configured_store, inventory, sync


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Read only, no store changes")
    args = parser.parse_args()
    key = api_key()
    store = configured_store()
    if not key or not store:
        raise SystemExit("Configure GEMINI_API_KEY and GEMINI_STORE_NAME first")
    print("DRY RUN" if args.dry_run else "SYNC", flush=True)
    with TemporaryDirectory() as tmp, genai.Client(api_key=key) as client:
        existing = inventory(client, store)
        tracked = {int(name[:-3]) for name in existing if name and name.endswith(".md")
                   and name[:-3].isdigit()}
        paths = export_articles(fetch_articles(tracked=tracked), Path(tmp))
        counts = sync(client, store, paths, args.dry_run, existing=existing)
        print(" ".join(f"{key}={value}" for key, value in counts.items()))


if __name__ == "__main__":
    try:
        main()
    except errors.APIError as exc:
        raise SystemExit(f"Gemini error {exc.code}: {exc.status}") from None
