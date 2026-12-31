export type ChatRole = "user" | "assistant";

export interface SourceLink {
  title: string;
  url?: string;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  text: string;
  sources?: SourceLink[];
  grounded?: boolean;
  isError?: boolean;
  errorCode?: string;
  retryPrompt?: string;
  createdAt: number;
}

export interface ChatApiRequestMessage {
  role: ChatRole;
  text: string;
}

export interface ChatApiResponse {
  reply: string;
  sources: SourceLink[];
  grounded: boolean;
}

export interface ChatApiErrorResponse {
  error: string;
  code?: string;
}
