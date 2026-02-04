export type ChatSource = {
  title: string;
  snippet: string;
  source_id: string;
};

export type ChatMessage = {
  role: "user" | "assistant" | "summary";
  content: string;
};

export type ChatRequest = {
  query: string;
  top_k?: number;
  min_score?: number;
  messages?: ChatMessage[];
};

export type ChatResponse = {
  answer: string;
  sources: ChatSource[];
};

export type DocumentInfo = {
  document_id: string;
  file_name: string;
  extracted_at_utc?: string | null;
  total_pages?: number | null;
  total_chars?: number | null;
};

export type DocumentListResponse = {
  documents: DocumentInfo[];
};

export type SummaryRequest = {
  messages: ChatMessage[];
};

export type SummaryResponse = {
  summary: string;
};
