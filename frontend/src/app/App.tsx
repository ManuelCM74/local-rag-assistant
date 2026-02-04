import { useEffect, useMemo, useState } from "react";
import { deleteDoc, listDocs, reindex, sendChat, summarizeChat, uploadDoc } from "../lib/api";
import type { ChatMessage, ChatSource, DocumentInfo } from "../lib/types";
import { Chat } from "../components/Chat";
import { DocsPanel } from "../components/DocsPanel";
import { SourcesPanel } from "../components/SourcesPanel";
import { SettingsDrawer } from "../components/SettingsDrawer";
import { UploadDocs } from "../components/UploadDocs";

export function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [summary, setSummary] = useState<string | null>(null);
  const [sources, setSources] = useState<ChatSource[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [topK, setTopK] = useState(5);
  const [minScore, setMinScore] = useState<number | "">(0.25);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [docs, setDocs] = useState<DocumentInfo[]>([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [docsError, setDocsError] = useState<string | null>(null);

  const settings = useMemo(
    () => ({
      topK,
      minScore: minScore === "" ? null : Number(minScore),
    }),
    [topK, minScore]
  );

  useEffect(() => {
    refreshDocs();
  }, []);

  async function handleSend(query: string) {
    if (docs.length === 0) {
      setError("No hay documentos indexados.");
      return;
    }
    setError(null);
    setLoading(true);
    const nextMessages = [...messages, { role: "user", content: query }];
    setMessages(nextMessages);

    try {
      const payloadMessages: ChatMessage[] = [];
      if (summary) {
        payloadMessages.push({ role: "summary", content: summary });
      }
      const tail = nextMessages.slice(-6);
      payloadMessages.push(...tail);
      const res = await sendChat({
        query,
        top_k: settings.topK,
        min_score: settings.minScore ?? undefined,
        messages: payloadMessages,
      });
      setMessages((prev) => [...prev, { role: "assistant", content: res.answer }]);
      setSources(res.sources);

      if (nextMessages.length >= 8) {
        const updatedMessages = [...nextMessages, { role: "assistant", content: res.answer }];
        try {
          const summaryRes = await summarizeChat({ messages: updatedMessages });
          setSummary(summaryRes.summary);
        } catch {
          // ignore summary errors
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error desconocido");
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(files: File[]) {
    if (files.length === 0) return;
    setUploadStatus(`Subiendo ${files.length} documento(s) y reindexando...`);
    try {
      for (const file of files) {
        await uploadDoc(file, false);
      }
      await reindex();
      setUploadStatus("Documentos indexados.");
      await refreshDocs();
    } catch (err) {
      setUploadStatus(err instanceof Error ? err.message : "Error al subir");
    }
  }

  async function refreshDocs() {
    setDocsLoading(true);
    setDocsError(null);
    try {
      const res = await listDocs();
      setDocs(res.documents);
    } catch (err) {
      const msg =
        err instanceof Error && err.message.includes("Failed to fetch")
          ? "No se pudo conectar al backend."
          : err instanceof Error
          ? err.message
          : "Error al cargar documentos";
      setDocsError(msg);
    } finally {
      setDocsLoading(false);
    }
  }

  async function handleDelete(doc: DocumentInfo) {
    const ok = confirm(`Borrar "${doc.file_name}"? Se reindexará todo.`);
    if (!ok) return;
    try {
      await deleteDoc(doc.document_id);
      await refreshDocs();
    } catch (err) {
      setDocsError(err instanceof Error ? err.message : "Error al borrar documento");
    }
  }

  return (
    <div className="app">
      <header className="hero">
        <h1 className="hero-title">Personal RAG Assistant</h1>
        <p className="hero-subtitle">
          Chat con tus documentos, citas incluidas. Ajusta el retrieval, sube nuevos PDFs y evalua la
          respuesta en tiempo real.
        </p>
      </header>

      <div className="layout">
        <section className="panel">
          <div className="chat-window">
            <Chat messages={messages} loading={loading} error={error} onSend={handleSend} />
          </div>
        </section>

        <aside className="panel">
          <SettingsDrawer
            topK={topK}
            minScore={minScore}
            onTopKChange={setTopK}
            onMinScoreChange={setMinScore}
          />
          <UploadDocs status={uploadStatus} onUpload={handleUpload} />
          <DocsPanel
            docs={docs}
            loading={docsLoading}
            error={docsError}
            onRefresh={refreshDocs}
            onDelete={handleDelete}
          />
          <SourcesPanel sources={sources} />
        </aside>
      </div>
    </div>
  );
}
