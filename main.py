"""Run one incremental sync against an existing Gemini File Search store."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from google import genai
from google.genai import errors, types

from converter import export_articles
from local_config import api_key
from scraper import fetch_articles
from uploader import STORE_FILE, upload

# The original 32 uploads predate custom metadata.
BASELINE = json.loads(Path(__file__).with_name("seed_hashes.json").read_text())


def digest_of(doc):
    for field in doc.custom_metadata or []:
        if field.key == "sha256":
            return field.string_value
    return BASELINE.get(doc.display_name)


def sync(client, store, paths, dry_run=False):
    documents = client.file_search_stores.documents
    existing = defaultdict(list)
    for doc in documents.list(parent=store):
        existing[doc.display_name].append(doc)

    counts = dict(added=0, updated=0, skipped=0)
    for path in paths:
        previous = existing[path.name]
        if any(d.state != types.DocumentState.STATE_ACTIVE for d in previous):
            raise RuntimeError(f"Check inactive document for {path.name}")
        digest = sha256(path.read_bytes()).hexdigest()
        current = next((d for d in previous if digest_of(d) == digest), None)
        action = "skipped" if current else "updated" if previous else "added"
        counts[action] += 1
        stale = [d for d in previous if d is not current]
        if not current or stale:
            print(f"{path.name} {action} old_versions={len(stale)}", flush=True)
        if dry_run:
            continue
        if not current:
            upload(client, store, path, digest)
        # Only retire prior versions after indexing succeeds. A retry can
        # finish interrupted cleanup without uploading the same content twice.
        for doc in stale:
            documents.delete(name=doc.name, config={"force": True})
    return counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Read only, no store changes")
    args = parser.parse_args()
    key = api_key()
    store = os.getenv("GEMINI_STORE_NAME") or (
        STORE_FILE.read_text().strip() if STORE_FILE.exists() else ""
    )
    if not key or not store.startswith("fileSearchStores/"):
        raise SystemExit("Configure GEMINI_API_KEY and GEMINI_STORE_NAME first")
    print("DRY RUN" if args.dry_run else "SYNC", flush=True)
    with TemporaryDirectory() as tmp, genai.Client(api_key=key) as client:
        paths = export_articles(fetch_articles(), Path(tmp))
        counts = sync(client, store, paths, args.dry_run)
        print(" ".join(f"{key}={value}" for key, value in counts.items()))


if __name__ == "__main__":
    try:
        main()
    except errors.APIError as exc:
        raise SystemExit(f"Gemini error {exc.code}: {exc.status}") from None
