import type {
  ChatRequest,
  ChatResponse,
  DocumentListResponse,
  SummaryRequest,
  SummaryResponse,
} from "./types";

const envUrl = import.meta.env.VITE_API_URL;
const inferredUrl = typeof window !== "undefined" ? `http://${window.location.hostname}:8000` : "";
const BASE_URL =
  envUrl && envUrl.trim().length > 0
    ? envUrl.trim()
    : inferredUrl || "http://localhost:8000";

async function parseJson<T>(res: Response): Promise<T> {
  const text = await res.text();
  try {
    return JSON.parse(text) as T;
  } catch (err) {
    throw new Error(
      `Invalid JSON from ${res.url}. Got: ${text.slice(0, 120)}...`
    );
  }
}

export async function sendChat(req: ChatRequest): Promise<ChatResponse> {
  const res = await fetch(`${BASE_URL}/chat/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    throw new Error(`Chat request failed: ${res.status}`);
  }
  return parseJson(res);
}

export async function uploadDoc(file: File, reindex: boolean = true): Promise<void> {
  const data = new FormData();
  data.append("file", file);

  const res = await fetch(`${BASE_URL}/docs/upload?reindex=${reindex ? "true" : "false"}`, {
    method: "POST",
    body: data,
  });

  if (!res.ok) {
    throw new Error(`Upload failed: ${res.status}`);
  }
}

export async function listDocs(): Promise<DocumentListResponse> {
  const res = await fetch(`${BASE_URL}/docs`);
  if (!res.ok) {
    throw new Error(`List docs failed: ${res.status}`);
  }
  return parseJson(res);
}

export async function deleteDoc(documentId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/docs/${encodeURIComponent(documentId)}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    throw new Error(`Delete failed: ${res.status}`);
  }
}

export async function reindex(): Promise<void> {
  const res = await fetch(`${BASE_URL}/admin/reindex`, {
    method: "POST",
  });
  if (!res.ok) {
    throw new Error(`Reindex failed: ${res.status}`);
  }
}

export async function summarizeChat(req: SummaryRequest): Promise<SummaryResponse> {
  const res = await fetch(`${BASE_URL}/chat/summarize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    throw new Error(`Summarize failed: ${res.status}`);
  }
  return parseJson(res);
}
