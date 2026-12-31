"""Index Markdown as countable, individually acknowledged File Search documents."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

from google import genai
from google.genai import errors, types

from local_config import api_key

STORE_FILE = Path(".gemini-store")
BASELINE = json.loads(Path(__file__).with_name("seed_hashes.json").read_text())
WINDOW, OVERLAP = 400, 40
CHUNKING = types.ChunkingConfig(white_space_config=types.WhiteSpaceConfig(
    max_tokens_per_chunk=WINDOW, max_overlap_tokens=OVERLAP))


def configured_store():
    name = os.getenv("GEMINI_STORE_NAME")
    if not name and STORE_FILE.is_file():
        name = STORE_FILE.read_text().strip()
    if name and not re.fullmatch(r"fileSearchStores/[a-zA-Z0-9_-]+", name):
        raise SystemExit("Invalid GEMINI_STORE_NAME or .gemini-store")
    return name


def get_store(stores):
    if name := configured_store():
        return name
    store = stores.create(config={"display_name": "atlas-sync"})
    STORE_FILE.write_text(store.name)
    return store.name


def split_article(text):
    """Repeat the title and citation. Slice the original text to keep Markdown spacing."""
    header, sep, body = text.partition("\n\n")
    if sep and body.startswith("Article URL: "):
        url, _, body = body.partition("\n")
        header += "\n\n" + url + "\n\n"
    else:
        header, body = "", text
    tokens = list(re.finditer(r"\S+", body))
    capacity = WINDOW - len(header.split())
    if not tokens or capacity <= OVERLAP:
        raise ValueError("Missing article body or oversized header")
    for start in range(0, len(tokens), capacity - OVERLAP):
        end = min(start + capacity, len(tokens))
        yield header + body[tokens[start].start():tokens[end - 1].end()] + "\n"
        if end == len(tokens):
            break


def upload(client, name, path, digest, part, total):
    stores = client.file_search_stores
    fields = {"sha256": digest, "part": f"{part}/{total}"}
    op = stores.upload_to_file_search_store(
        file=str(path), file_search_store_name=name,
        config=types.UploadToFileSearchStoreConfig(
            display_name=path.name, mime_type="text/markdown", chunking_config=CHUNKING,
            custom_metadata=[types.CustomMetadata(key=k, string_value=v)
                             for k, v in fields.items()],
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


def inventory(client, store):
    existing = defaultdict(list)
    for doc in client.file_search_stores.documents.list(parent=store):
        existing[doc.display_name].append(doc)
    return existing


def match_parts(previous, digest, total):
    """Keep one complete legacy upload or one copy of each matching indexed part."""
    keep = {}
    for doc in previous:
        if doc.state != types.DocumentState.STATE_ACTIVE:
            raise RuntimeError(f"Check inactive document for {doc.display_name}")
        fields = {m.key: m.string_value for m in doc.custom_metadata or []}
        if fields.get("sha256", BASELINE.get(doc.display_name)) != digest:
            continue
        keep.setdefault(fields.get("part"), doc.name)
    if None in keep:
        return {None: keep[None]}
    return {i: keep[f"{i}/{total}"] for i in range(1, total + 1)
            if f"{i}/{total}" in keep}


def sync(client, store, paths, dry_run=False, *, existing=None):
    if existing is None:
        existing = inventory(client, store)
    counts = dict(added=0, updated=0, skipped=0)
    indexed = legacy = 0
    for path in paths:
        previous = existing.get(path.name, [])
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        parts = list(split_article(data.decode("utf-8")))
        keep = match_parts(previous, digest, len(parts))
        legacy += int(None in keep)
        missing = [] if None in keep else [
            i for i in range(1, len(parts) + 1) if i not in keep]
        action = "skipped" if not missing else "updated" if previous else "added"
        counts[action] += 1
        stale = [d for d in previous if d.name not in keep.values()]
        if missing or stale:
            print(f"{path.name} {action} chunks_to_index={len(missing)} old_versions={len(stale)}",
                  flush=True)
        if dry_run:
            continue
        if missing:
            with TemporaryDirectory() as folder:
                chunk = Path(folder) / path.name
                for i in missing:
                    chunk.write_text(parts[i - 1], encoding="utf-8")
                    upload(client, store, chunk, digest, i, len(parts))
                    indexed += 1
        # All replacement parts succeeded. Retrying interrupted cleanup is safe.
        for doc in stale:
            client.file_search_stores.documents.delete(name=doc.name, config={"force": True})
    if not dry_run:
        print(f"Indexed files={counts['added'] + counts['updated']} chunks={indexed} (this run)")
        if legacy:
            print(f"Unchanged legacy files={legacy} (Gemini internal chunk count unavailable)")
    return counts


def seed(client, name, files):
    counts = sync(client, name, files)
    store = client.file_search_stores.get(name=name)
    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    print(f"Active documents={store.active_documents_count or 0}")
    if store.pending_documents_count or store.failed_documents_count:
        raise SystemExit("Check store: pending or failed documents")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    files = sorted(Path("data").glob("*.md"))
    if len(files) < 30 or Path("data/360051014713.md") not in files:
        raise SystemExit("Run python converter.py first")
    total = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        if not path.stem.isdigit() or "Article URL: https://support.optisigns.com/" not in text:
            raise SystemExit(f"Unexpected input: {path}")
        total += sum(1 for _ in split_article(text))
    print(f"Files={len(files)} Planned chunks={total} Max words={WINDOW} Overlap={OVERLAP}")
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
