import { useEffect, useRef, useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";
import {
  AlertCircle,
  ArrowUp,
  ArrowUpRight,
  Loader2,
  RotateCcw,
  SquarePen,
} from "lucide-react";
import { MarkdownMessage } from "./components/MarkdownMessage";
import { RobotIcon } from "./components/RobotIcon";
import { SourceLinks } from "./components/SourceLinks";
import {
  getUniqueCitationUrls,

} from "./utils/citations";
import type {
  ChatApiErrorResponse,
  ChatApiRequestMessage,
  ChatApiResponse,
  ChatMessage,
} from "./types";

const SUGGESTED_QUESTIONS = [
  "How do I add a YouTube video?",
  "How do I pair a new screen?",
  "How do I create a playlist?",
] as const;

function createMessageId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const abortControllerRef = useRef<AbortController | null>(null);
  const latestUserMessageRef = useRef<HTMLDivElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    if (messages.length === 0) {
      return;
    }
    const lastMessage = messages[messages.length - 1];
    if (lastMessage.role === "assistant" && latestUserMessageRef.current) {
      latestUserMessageRef.current.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
      return;
    }
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) {
      return;
    }
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  async function submitPrompt(rawPrompt: string, baseHistory?: ChatMessage[]) {
    const trimmed = rawPrompt.trim();
    if (!trimmed || isLoading) {
      return;
    }

    const priorMessages = (baseHistory ?? messages).filter((msg) => !msg.isError);
    const userMessage: ChatMessage = {
      id: createMessageId(),
      role: "user",
      text: trimmed,
      createdAt: Date.now(),
    };

    const nextHistory = [...priorMessages, userMessage];
    setMessages((current) =>
      baseHistory ? nextHistory : [...current, userMessage],
    );
    setInput("");
    setIsLoading(true);

    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    const payloadMessages: ChatApiRequestMessage[] = nextHistory.slice(-9).map((msg) => ({
      role: msg.role,
      text: msg.text,
    }));

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: payloadMessages }),
        signal: controller.signal,
      });

      const data = (await response.json().catch(() => null)) as
        | ChatApiResponse
        | ChatApiErrorResponse
        | null;

      if (!response.ok) {
        const errorText =
          data && "error" in data && typeof data.error === "string"
            ? data.error
            : `Request failed with status ${response.status}. Please try again.`;
        const errorCode =
          data && "code" in data && typeof data.code === "string"
            ? data.code
            : undefined;
        setMessages((current) => [
          ...current,
          {
            id: createMessageId(),
            role: "assistant",
            text: errorText,
            isError: true,
            errorCode,
            retryPrompt: trimmed,
            createdAt: Date.now(),
          },
        ]);
        return;
      }

      if (!data || !("reply" in data) || typeof data.reply !== "string") {
        throw new Error("Received an unexpected response format from the server.");
      }

      const assistantMessage: ChatMessage = {
        id: createMessageId(),
        role: "assistant",
        text: data.reply,
        sources: Array.isArray(data.sources) ? data.sources.slice(0, 3) : [],
        grounded: Boolean(data.grounded),
        createdAt: Date.now(),
      };

      setMessages((current) => [...current, assistantMessage]);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      const message =
        err instanceof Error && err.message
          ? err.message
          : "Unable to reach the server. Please check your connection and try again.";
      setMessages((current) => [
        ...current,
        {
          id: createMessageId(),
          role: "assistant",
          text: message,
          isError: true,
          retryPrompt: trimmed,
          createdAt: Date.now(),
        },
      ]);
    } finally {
      if (abortControllerRef.current === controller) {
        abortControllerRef.current = null;
        setIsLoading(false);
        requestAnimationFrame(() => {
          textareaRef.current?.focus();
        });
      }
    }
  }

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitPrompt(input);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitPrompt(input);
    }
  }

  function handleRetry(errorMessage: ChatMessage) {
    if (!errorMessage.retryPrompt || isLoading) {
      return;
    }
    const errorIndex = messages.findIndex((msg) => msg.id === errorMessage.id);
    if (errorIndex === -1) {
      return;
    }
    const precedingWithoutDuplicateUser = messages.slice(0, errorIndex);
    const lastBeforeError =
      precedingWithoutDuplicateUser[precedingWithoutDuplicateUser.length - 1];
    const baseHistory =
      lastBeforeError?.role === "user" &&
      lastBeforeError.text === errorMessage.retryPrompt
        ? precedingWithoutDuplicateUser.slice(0, -1)
        : precedingWithoutDuplicateUser;

    void submitPrompt(errorMessage.retryPrompt, baseHistory);
  }

  function handleNewChat() {
    abortControllerRef.current?.abort();
    abortControllerRef.current = null;
    setMessages([]);
    setInput("");
    setIsLoading(false);
    requestAnimationFrame(() => {
      textareaRef.current?.focus();
    });
  }

  const canSend = input.trim().length > 0 && !isLoading;
  const isEmpty = messages.length === 0 && !isLoading;
  const lastUserMessageIndex = messages.reduce(
    (lastIdx, msg, idx) => (msg.role === "user" ? idx : lastIdx),
    -1,
  );

  return (
    <div className="flex h-dvh flex-col bg-white text-gray-900">
      <header className="shrink-0 border-b border-gray-200 bg-white">
        <div className="mx-auto flex w-full max-w-[900px] items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-gray-200 bg-white">
              <RobotIcon className="h-6 w-6" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-[17px] leading-tight font-semibold tracking-tight text-gray-900">
                OptiBot
              </h1>
              <p className="truncate text-xs leading-tight text-gray-500">
                OptiSigns Support Assistant
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleNewChat}
            className="inline-flex h-9 shrink-0 items-center gap-2 whitespace-nowrap rounded-lg border border-gray-200 bg-white px-3.5 text-sm font-medium text-gray-700 transition-colors hover:border-gray-300 hover:bg-gray-50 hover:text-gray-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#14B8A6] focus-visible:ring-offset-1"
          >
            <SquarePen className="h-4 w-4 text-gray-500" aria-hidden="true" />
            <span>New Chat</span>
          </button>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full w-full max-w-[900px] flex-col px-4 sm:px-6">
          {isEmpty ? (
            <section
              aria-label="Welcome"
              className="flex flex-1 flex-col items-center justify-center py-12 text-center"
            >
              <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-gray-200 bg-white">
                <RobotIcon className="h-9 w-9" />
              </div>

              <h2 className="max-w-lg text-2xl font-semibold tracking-tight text-gray-900 [text-wrap:balance] sm:text-[26px]">
                How can I help with OptiSigns?
              </h2>
              <p className="mt-2.5 max-w-md text-[15px] leading-relaxed text-gray-500">
                Ask about screen pairing, playlists, apps, or playback. Replies
                are grounded in OptiSigns support documentation.
              </p>

              <div className="mt-8 grid w-full max-w-2xl grid-cols-1 gap-3 sm:grid-cols-3">
                {SUGGESTED_QUESTIONS.map((question) => (
                  <button
                    key={question}
                    type="button"
                    onClick={() => void submitPrompt(question)}
                    className="group flex min-h-[76px] flex-col items-start justify-between rounded-xl border border-gray-200 bg-white p-4 text-left transition-colors hover:border-[#14B8A6] hover:bg-gray-50/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#14B8A6]"
                  >
                    <span className="text-[14px] leading-snug font-medium text-gray-800 group-hover:text-gray-900">
                      {question}
                    </span>
                    <ArrowUpRight
                      className="mt-3 h-4 w-4 text-gray-400 transition-colors group-hover:text-[#0F766E]"
                      aria-hidden="true"
                    />
                  </button>
                ))}
              </div>
            </section>
          ) : (
            <div
              className="flex flex-1 flex-col gap-5 py-5 sm:py-6"
              role="log"
              aria-live="polite"
              aria-label="Conversation"
            >
              {messages.map((message, index) => {
                if (message.role === "user") {
                  return (
                    <div
                      key={message.id}
                      ref={
                        index === lastUserMessageIndex
                          ? latestUserMessageRef
                          : null
                      }
                      className="flex scroll-mt-5 justify-end"
                    >
                      <div className="max-w-[82%] rounded-2xl rounded-br-sm border border-gray-200 bg-gray-100 px-4 py-2.5 text-[15px] leading-relaxed text-gray-900 whitespace-pre-wrap break-words sm:max-w-[75%]">
                        {message.text}
                      </div>
                    </div>
                  );
                }

                if (message.isError) {
                  return (
                    <div
                      key={message.id}
                      className="flex items-start gap-3"
                      role="alert"
                    >
                      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white">
                        <RobotIcon className="h-5 w-5" />
                      </div>
                      <div className="min-w-0 flex-1 rounded-xl border border-red-200 bg-red-50/60 px-4 py-3">
                        <div className="flex items-start gap-2.5">
                          <AlertCircle
                            className="mt-0.5 h-4 w-4 shrink-0 text-red-600"
                            aria-hidden="true"
                          />
                          <div className="min-w-0 flex-1">
                            <p className="text-sm font-medium text-red-900">
                              Unable to retrieve an answer
                            </p>
                            <p className="mt-1 text-sm leading-relaxed text-red-800">
                              {message.text}
                            </p>
                            {message.retryPrompt ? (
                              <button
                                type="button"
                                onClick={() => handleRetry(message)}
                                disabled={isLoading}
                                className="mt-3 inline-flex h-8 items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 text-xs font-medium text-red-800 transition-colors hover:bg-red-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-400 disabled:opacity-50"
                              >
                                <RotateCcw
                                  className="h-3.5 w-3.5"
                                  aria-hidden="true"
                                />
                                <span>Retry</span>
                              </button>
                            ) : null}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                }

                const citationUrls = getUniqueCitationUrls(message.sources);
                const bodyMarkdown = message.text;
                return (
                  <article
                    key={message.id}
                    className="flex items-start gap-3"
                  >
                    <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white">
                      <RobotIcon className="h-5 w-5" />
                    </div>
                    <div className="min-w-0 flex-1 pt-0.5">
                      <p className="mb-1 text-xs font-semibold text-gray-900">
                        OptiBot
                      </p>
                      <MarkdownMessage content={bodyMarkdown} />
                      {citationUrls.length > 0 && message.sources ? (
                        <SourceLinks sources={message.sources} />
                      ) : null}
                    </div>
                  </article>
                );
              })}

              {isLoading ? (
                <div
                  className="flex items-start gap-3"
                  role="status"
                  aria-label="Generating answer"
                >
                  <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-gray-200 bg-white">
                    <RobotIcon className="h-5 w-5" />
                  </div>
                  <div className="flex items-center gap-2.5 pt-2 text-sm text-gray-600">
                    <Loader2
                      className="h-4 w-4 animate-spin text-[#14B8A6]"
                      aria-hidden="true"
                    />
                    <span>Searching OptiSigns documentation...</span>
                  </div>
                </div>
              ) : null}

              <div ref={messagesEndRef} className="h-2 shrink-0" />
            </div>
          )}
        </div>
      </main>

      <footer className="shrink-0 border-t border-gray-200 bg-white">
        <div className="mx-auto w-full max-w-[900px] px-4 py-3.5 sm:px-6">
          <form
            onSubmit={handleFormSubmit}
            className="flex items-end gap-2 rounded-xl border border-gray-200 bg-white p-2 transition-colors focus-within:border-[#14B8A6] focus-within:ring-2 focus-within:ring-[#14B8A6]/15"
          >
            <label htmlFor="chat-input" className="sr-only">
              Ask a question about OptiSigns
            </label>
            <textarea
              ref={textareaRef}
              id="chat-input"
              rows={1}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about OptiSigns..."
              disabled={isLoading}
              maxLength={2000}
              className="max-h-40 min-h-[40px] flex-1 resize-none bg-transparent px-2.5 py-2 text-[15px] leading-6 text-gray-900 placeholder:text-gray-400 focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={!canSend}
              aria-label="Send message"
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#0D9488] text-white transition-colors hover:bg-[#0F766E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#14B8A6] focus-visible:ring-offset-1 disabled:cursor-not-allowed disabled:bg-gray-200 disabled:text-gray-400"
            >
              {isLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <ArrowUp className="h-4 w-4" strokeWidth={2.25} aria-hidden="true" />
              )}
            </button>
          </form>
          <p className="mt-2 text-center text-xs text-gray-500">
            OptiBot answers using OptiSigns support articles. Press Enter to
            send, Shift+Enter for a new line.
          </p>
        </div>
      </footer>
    </div>
  );
}
