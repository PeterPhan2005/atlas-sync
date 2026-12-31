"""Ask Gemini a question and compare its citations with retrieved documents."""
from local_config import api_key
import os
from pathlib import Path
import re
import sys
import time
import httpx2

from google import genai
from google.genai import errors, types

QUESTION = "How do I add a YouTube video?"


def retrieved_urls(metadata):
    urls = set()
    for chunk in (metadata.grounding_chunks or []) if metadata else []:
        source = chunk.retrieved_context
        if not source or not re.fullmatch(r"[0-9]+\.md", source.title or ""):
            continue
        path = Path("data") / source.title
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines()[:3]:
                if line.startswith("Article URL: https://support.optisigns.com/"):
                    urls.add(line.removeprefix("Article URL: ").strip())
    return urls


def ask(client, store, question):
    search = types.FileSearch(file_search_store_names=[store])
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=(
            "Use File Search. Include relevant prerequisites and the exact menu path "
            "in the guide. Use at most five short steps. End with plain Article URL: "
            "lines copied from the documents. If the documents do not establish the "
            "answer, say you cannot confirm it, without guessing.\n\n" + question
        ),
        config=types.GenerateContentConfig(
            system_instruction=Path("system_prompt.txt").read_text().strip(),
            tools=[types.Tool(file_search=search)],
        ),
    )
    if not response.candidates or not response.text:
        raise SystemExit("No answer returned.")
    urls = retrieved_urls(response.candidates[0].grounding_metadata)
    print(format_answer(response.text, urls))


FALLBACK = "I can't confirm that from the available OptiSigns documentation."


def format_answer(text, urls):
    """Only render answers with explicit citations matching File Search results."""
    links = re.findall(r"https?://[^\s<>\[\]()]+", text)
    articles = list(dict.fromkeys(
        link.rstrip(".,;:!?") for link in links
        if link.startswith("https://support.optisigns.com/hc/en-us/articles/")
    ))
    if not 1 <= len(articles) <= 3 or not set(articles) <= urls:
        return FALLBACK

    body = []
    for line in text.splitlines():
        if re.match(r"^[\s*#>-]*Article URL:", line, re.I):
            continue
        for url in articles:
            line = re.sub(r"\[([^\]]+)\]\(" + re.escape(url) + r"\)", r"\1", line)
            line = line.replace(url, "")
        body.append(line.rstrip())
    answer = "\n".join(body).strip()
    if not answer:
        return FALLBACK
    return answer + "\n\n" + "\n".join(f"Article URL: {url}" for url in articles)


if __name__ == "__main__":
    key = api_key()
    store = os.getenv("GEMINI_STORE_NAME") or Path(".gemini-store").read_text().strip()
    if not key:
        raise SystemExit("Missing API key")
    question = " ".join(sys.argv[1:]) or QUESTION
    print("Question:", question, "\n")
    print("Waiting for Gemini File Search (120s timeout)...", flush=True)
    start = time.monotonic()
    options = types.HttpOptions(timeout=120000, retry_options={"attempts": 1})
    try:
        with genai.Client(api_key=key, http_options=options) as client:
            ask(client, store, question)
    except errors.APIError as error:
        raise SystemExit(f"API error {error.code}: {error.status}") from None
    except (httpx2.TimeoutException, TimeoutError):
        raise SystemExit("Gemini request timed out. Retry later.") from None
    except httpx2.RequestError:
        raise SystemExit("Connection failed. Check your network.") from None
    finally:
        print(f"Elapsed: {time.monotonic() - start:.1f}s")
