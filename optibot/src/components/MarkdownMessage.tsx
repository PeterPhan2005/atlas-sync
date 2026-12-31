import ReactMarkdown from "react-markdown";
import type { Components } from "react-markdown";
import remarkGfm from "remark-gfm";

interface MarkdownMessageProps {
  content: string;
}

function safeHref(rawUrl: string | undefined): string | undefined {
  if (!rawUrl) {
    return undefined;
  }
  try {
    const parsed = new URL(rawUrl, window.location.origin);
    if (parsed.protocol === "https:" && ["app.optisigns.com", "www.optisigns.com", "optisigns.com"].includes(parsed.hostname)) {
      return parsed.toString();
    }
    return undefined;
  } catch {
    return undefined;
  }
}

const markdownComponents: Components = {
  img: () => null,
  h1: ({ children }) => (
    <h1 className="mt-4 mb-2 text-lg font-semibold text-gray-900 first:mt-0">
      {children}
    </h1>
  ),
  h2: ({ children }) => (
    <h2 className="mt-4 mb-2 text-base font-semibold text-gray-900 first:mt-0">
      {children}
    </h2>
  ),
  h3: ({ children }) => (
    <h3 className="mt-3 mb-1.5 text-[15px] font-semibold text-gray-900 first:mt-0">
      {children}
    </h3>
  ),
  p: ({ children }) => (
    <p className="mb-3 text-[15px] leading-relaxed text-gray-800 last:mb-0">
      {children}
    </p>
  ),
  ul: ({ children }) => (
    <ul className="mb-3 list-disc space-y-1.5 pl-5 text-[15px] leading-relaxed text-gray-800 last:mb-0">
      {children}
    </ul>
  ),
  ol: ({ children }) => (
    <ol className="mb-3 list-decimal space-y-1.5 pl-5 text-[15px] leading-relaxed text-gray-800 last:mb-0">
      {children}
    </ol>
  ),
  li: ({ children }) => <li className="pl-0.5 marker:text-gray-400">{children}</li>,
  strong: ({ children }) => (
    <strong className="font-semibold text-gray-900">{children}</strong>
  ),
  em: ({ children }) => <em className="italic text-gray-800">{children}</em>,
  a: ({ href, children }) => {
    const validated = safeHref(href);
    if (!validated) {
      return <span className="text-gray-800">{children}</span>;
    }
    return (
      <a
        href={validated}
        target="_blank"
        rel="noopener noreferrer"
        className="font-medium text-[#0F766E] underline decoration-[#14B8A6]/50 underline-offset-2 transition-colors hover:text-[#0D9488] hover:decoration-[#0D9488] break-words"
      >
        {children}
      </a>
    );
  },
  blockquote: ({ children }) => (
    <blockquote className="my-3 rounded-lg border border-gray-200 bg-gray-50 px-4 py-2.5 text-[14px] text-gray-700">
      {children}
    </blockquote>
  ),
  code: ({ className, children }) => {
    const isBlock = Boolean(className?.includes("language-"));
    if (isBlock) {
      return (
        <code className="font-mono text-[13px] leading-relaxed text-gray-800">
          {children}
        </code>
      );
    }
    return (
      <code className="rounded bg-gray-100 px-1.5 py-0.5 font-mono text-[13px] text-gray-800">
        {children}
      </code>
    );
  },
  pre: ({ children }) => (
    <pre className="my-3 overflow-x-auto rounded-lg border border-gray-200 bg-gray-50 p-3.5 text-left">
      {children}
    </pre>
  ),
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto rounded-lg border border-gray-200">
      <table className="w-full border-collapse text-left text-[14px]">
        {children}
      </table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="border-b border-gray-200 bg-gray-50 text-gray-700">
      {children}
    </thead>
  ),
  th: ({ children }) => (
    <th className="px-3 py-2 font-semibold whitespace-nowrap">{children}</th>
  ),
  td: ({ children }) => (
    <td className="border-t border-gray-100 px-3 py-2 text-gray-800">
      {children}
    </td>
  ),
  hr: () => <hr className="my-4 border-gray-200" />,
};

export function MarkdownMessage({ content }: MarkdownMessageProps) {
  return (
    <div className="min-w-0 break-words">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={markdownComponents}
        urlTransform={(url) => safeHref(url) ?? ""}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
