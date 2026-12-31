import { getUniqueCitationUrls } from "../utils/citations";
import type { SourceLink } from "../types";

interface SourceLinksProps {
  sources: SourceLink[];
}

export function SourceLinks({ sources }: SourceLinksProps) {
  const citationUrls = getUniqueCitationUrls(sources);
  if (citationUrls.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 border-t border-gray-100 pt-3">
      <ul className="space-y-1.5">
        {citationUrls.map((url) => (
          <li
            key={url}
            className="text-[13px] leading-relaxed text-gray-700 break-words"
          >
            <span className="font-medium text-gray-900">Article URL: </span>
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="break-all text-[#0F766E] underline decoration-[#14B8A6]/45 underline-offset-2 transition-colors hover:text-[#0D9488] hover:decoration-[#0D9488] focus-visible:rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#14B8A6]"
            >
              {url}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
