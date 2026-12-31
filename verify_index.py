"""Optional live check. Only creates and removes its own temporary store."""
from hashlib import sha256
from pathlib import Path

from google import genai
from google.genai import errors

from local_config import api_key
from uploader import inventory, match_parts, seed, split_article


def verify(client, paths):
    stores = client.file_search_stores
    temp = stores.create(config={"display_name": "atlas-index-check"})
    print("Created isolated verification store", flush=True)
    try:
        seed(client, temp.name, paths)
        rows = inventory(client, temp.name)
        verified = 0
        for path in paths:
            parts = len(list(split_article(path.read_text(encoding="utf-8"))))
            digest = sha256(path.read_bytes()).hexdigest()
            keep = match_parts(rows[path.name], digest, parts)
            if len(rows[path.name]) != parts or set(keep) != set(range(1, parts + 1)):
                raise RuntimeError(f"Missing or duplicate chunks for {path.name}")
            verified += parts
        print(f"Verified files={len(paths)} active application chunks={verified}")
    finally:
        stores.delete(name=temp.name, config={"force": True})
        print("Deleted temporary verification store")


if __name__ == "__main__":
    files = sorted(Path("data").glob("*.md"))
    if not files or any(not p.stem.isdigit() or
                        "Article URL: https://support.optisigns.com/" not in p.read_text()
                        for p in files):
        raise SystemExit("Run python converter.py first")
    try:
        with genai.Client(api_key=api_key()) as client:
            verify(client, files)
    except errors.APIError as error:
        raise SystemExit(f"Gemini error {error.code}: {error.status}") from None
