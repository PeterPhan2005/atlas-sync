"""Exercise the real sync logic using temporary files and an in-memory store."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from uploader import sync
from google.genai import types


class MemoryStore:
    def __init__(self):
        self.documents = self
        self.rows = {}
        self.uploads = self.deletes = 0

    def list(self, *, parent):
        return list(self.rows.values())

    def upload_to_file_search_store(self, *, file, file_search_store_name, config):
        self.uploads += 1
        name = f"demo/{self.uploads}"
        self.rows[name] = types.Document(
            name=name, display_name=config.display_name,
            custom_metadata=config.custom_metadata, state=types.DocumentState.STATE_ACTIVE,
        )
        return SimpleNamespace(done=True, error=None)

    def delete(self, *, name, config):
        del self.rows[name]
        self.deletes += 1


def demo():
    print("OFFLINE DEMO | In-memory store | No Gemini requests")
    store = MemoryStore()
    client = SimpleNamespace(file_search_stores=store)
    with TemporaryDirectory() as tmp:
        a, b, c = [Path(tmp) / f"{i}.md" for i in (101, 102, 103)]
        a.write_text("# Screens")
        b.write_text("# Playlists")
        print("\nSetup: index two sample articles")
        sync(client, "demo", [a, b])
        b.write_text("# Playlists\nCreate a playlist.")
        c.write_text("# YouTube")
        for label, expected in [
            ("Run 1: 101 unchanged, 102 edited, 103 new", (1, 1, 1, 2, 1)),
            ("Run 2: same input", (0, 0, 3, 0, 0)),
        ]:
            print("\n" + label)
            before = store.uploads, store.deletes
            counts = sync(client, "demo", [a, b, c])
            uploads, deletes = store.uploads - before[0], store.deletes - before[1]
            print("added={added} updated={updated} skipped={skipped}".format(**counts))
            print(f"Mock uploads={uploads} deletes={deletes} active={len(store.rows)}")
            if (*counts.values(), uploads, deletes) != expected or len(store.rows) != 3:
                raise AssertionError("Unexpected sync result")
        print("\nPASS: repeated sync performed zero writes.")


if __name__ == "__main__":
    demo()
