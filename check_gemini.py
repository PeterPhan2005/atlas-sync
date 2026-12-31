"""Run one File Search check against a temporary store."""
from getpass import getpass
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
import time

from google import genai
from google.genai import types


def check(client, path, code):
    stores = client.file_search_stores
    store = stores.create(config={"display_name": "temporary-search-check"})
    print("Created", store.name)
    try:
        operation = stores.upload_to_file_search_store(
            file=str(path), file_search_store_name=store.name,
            config={"display_name": path.name, "mime_type": "text/markdown"},
        )
        deadline = time.monotonic() + 120
        while not operation.done:
            if time.monotonic() > deadline:
                raise TimeoutError("Indexing exceeded 120 seconds")
            time.sleep(3)
            operation = client.operations.get(operation)
        if operation.error:
            raise RuntimeError("Indexing failed")
        print("Markdown indexed")
        search = types.FileSearch(file_search_store_names=[store.name])
        reply = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents="Use File Search. What is the demo screen code in the document?",
            config=types.GenerateContentConfig(tools=[types.Tool(file_search=search)]),
        )
        metadata = reply.candidates[0].grounding_metadata if reply.candidates else None
        sources = [c.retrieved_context for c in (metadata.grounding_chunks or [])
                   if c.retrieved_context] if metadata else []
        print("Answer:", reply.text)
        print("Sources:", [s.title for s in sources])
        if code not in (reply.text or "") or not sources:
            raise RuntimeError("Missing expected code or source")
        print("PASS")
    finally:
        stores.delete(name=store.name, config={"force": True})
        print("Temporary store deleted")


if __name__ == "__main__":
    key = getpass("Gemini API key (hidden): ").strip()
    if not key:
        raise SystemExit("No key entered")
    with TemporaryDirectory() as folder, genai.Client(api_key=key) as client:
        path = Path(folder) / "demo.md"
        code = token_hex(6)
        path.write_text(f"# Demo screen\n\nThe demo screen code is {code}.\n")
        try:
            check(client, path, code)
        except genai.errors.APIError as error:
            raise SystemExit(f"API error {error.code}: {error.status}") from None
