"""Seed a persistent Gemini File Search store from exported Markdown."""
import argparse
from hashlib import sha256
from local_config import api_key
import os
from pathlib import Path
import time

from google import genai
from google.genai import errors, types

STORE_FILE = Path(".gemini-store")
CHUNKING = types.ChunkingConfig(
    white_space_config=types.WhiteSpaceConfig(max_tokens_per_chunk=400, max_overlap_tokens=40)
)


def get_store(stores):
    if name := os.getenv("GEMINI_STORE_NAME"):
        return name
    if STORE_FILE.exists():
        return STORE_FILE.read_text().strip()
    store = stores.create(config={"display_name": "atlas-sync"})
    STORE_FILE.write_text(store.name)
    return store.name


def upload(client, name, path, digest):
    stores = client.file_search_stores
    op = stores.upload_to_file_search_store(
        file=str(path), file_search_store_name=name,
        config=types.UploadToFileSearchStoreConfig(
            display_name=path.name, mime_type="text/markdown", chunking_config=CHUNKING,
            custom_metadata=[types.CustomMetadata(key="sha256", string_value=digest)],
        ),
    )
    deadline = time.monotonic() + 180
    while not op.done:
        if time.monotonic() > deadline:
            raise SystemExit(f"Timeout indexing {path.name}")
        time.sleep(3)
        op = client.operations.get(op)
    if op.error:
        raise SystemExit(f"Indexing failed for {path.name}: {op.error.code}")


def seed(client, name, files):
    stores = client.file_search_stores
    existing = {doc.display_name: doc.state for doc in stores.documents.list(parent=name)}
    uploaded = skipped = 0
    for index, path in enumerate(files, 1):
        if path.name in existing:
            if existing[path.name] != types.DocumentState.STATE_ACTIVE:
                raise SystemExit(f"{path.name}: {existing[path.name]}")
            skipped += 1
            continue
        print(f"[{index}/{len(files)}] Uploading {path.name}", flush=True)
        upload(client, name, path, sha256(path.read_bytes()).hexdigest())
        uploaded += 1
    store = stores.get(name=name)
    print(f"Uploaded={uploaded} Skipped={skipped} Active={store.active_documents_count or 0}")
    print("Embedded chunks: count unavailable in store metadata")
    if store.pending_documents_count or store.failed_documents_count:
        raise SystemExit("Check store: pending or failed documents")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    files = sorted(Path("data").glob("*.md"))
    if len(files) < 30 or Path("data/360051014713.md") not in files:
        raise SystemExit("Run python converter.py first")
    for path in files:
        if not path.stem.isdigit() or "Article URL: https://support.optisigns.com/" not in path.read_text():
            raise SystemExit(f"Unexpected input: {path}")
    print(f"Files={len(files)} Max tokens=400 Overlap=40")
    if args.dry_run:
        return
    key = api_key()
    if not key:
        raise SystemExit("Missing key")
    try:
        with genai.Client(api_key=key) as client:
            name = get_store(client.file_search_stores)
            print("Store:", name)
            seed(client, name, files)
    except errors.APIError as error:
        raise SystemExit(f"API error {error.code}: {error.status}") from None


if __name__ == "__main__":
    main()
