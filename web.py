"""Local demo server for the Google AI Studio React export."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

import httpx2
from google import genai
from google.genai import errors, types

from assistant import ask
from local_config import api_key
from uploader import configured_store

ADDRESS = "127.0.0.1:8080"


def chat(client, store, messages):
    if not isinstance(messages, list) or not 1 <= len(messages) <= 9:
        raise ValueError
    history = []
    for item in messages:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            raise ValueError
        text = item.get("text")
        role = "user" if item["role"] == "user" else "model"
        if not isinstance(text, str) or not text.strip() or len(text) > (2000 if role == "user" else 8000):
            raise ValueError
        history.append(types.Content(role=role, parts=[types.Part(text=text)]))
    if role != "user":
        raise ValueError
    result = ask(client, store, text, history[:-1])
    body, _, refs = result.partition("\n\nArticle URL: ")
    sources = [{"title": url, "url": url} for url in refs.split("\nArticle URL: ") if url]
    return dict(reply=body, sources=sources, grounded=bool(sources))


class Handler(SimpleHTTPRequestHandler):
    def respond(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path != "/api/chat" or self.headers.get("Host") != ADDRESS or (
            self.headers.get("Origin") != "http://" + ADDRESS
        ):
            return self.respond(403, {"error": "Use the local demo URL."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 131072 or self.headers.get_content_type() != "application/json":
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError
            result = chat(self.server.client, self.server.store, payload.get("messages"))
        except ValueError:
            return self.respond(400, {"error": "Invalid message. Start a new chat."})
        except (errors.APIError, httpx2.RequestError, TimeoutError):
            return self.respond(503, {"error": "Gemini is unavailable. Please retry later."})
        self.respond(200, result)


if __name__ == "__main__":
    dist = Path("optibot/dist")
    if not (dist / "index.html").is_file():
        raise SystemExit("Build optibot first")
    key = api_key()
    store = configured_store()
    if not key or not store:
        raise SystemExit("Configure Gemini and run uploader.py first")
    handler = partial(Handler, directory=str(dist))
    with ThreadingHTTPServer(("127.0.0.1", 8080), handler) as server, genai.Client(
        api_key=key, http_options=types.HttpOptions(timeout=120000, retry_options={"attempts": 1})
    ) as client:
        server.client, server.store = client, store
        print("http://" + ADDRESS, flush=True)
        server.serve_forever()
