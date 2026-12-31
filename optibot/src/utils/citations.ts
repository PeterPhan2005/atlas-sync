import type { SourceLink } from "../types";

export function getUniqueCitationUrls(sources: SourceLink[] = []): string[] {
  const urls = sources.map(source => source.url).filter(
    (url): url is string => !!url && url.startsWith("https://support.optisigns.com/hc/en-us/articles/")
  );
  return [...new Set(urls)].slice(0, 3);
}
