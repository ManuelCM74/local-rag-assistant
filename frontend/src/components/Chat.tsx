import { useState } from "react";
import type { ChatMessage } from "../lib/types";

export function Chat({
  messages,
  loading,
  error,
  onSend,
}: {
  messages: ChatMessage[];
  loading: boolean;
  error: string | null;
  onSend: (query: string) => void;
}) {
  const [input, setInput] = useState("");

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!input.trim() || loading) {
      return;
    }
    onSend(input.trim());
    setInput("");
  }

  return (
    <>
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="chat-bubble assistant">
            Escribe una pregunta sobre tus documentos para empezar.
          </div>
        ) : null}
        {messages.map((msg, idx) => (
          <div key={`${msg.role}-${idx}`} className={`chat-bubble ${msg.role}`}>
            {msg.content}
          </div>
        ))}
        {loading ? <div className="chat-bubble assistant">Pensando...</div> : null}
        {error ? <div className="chat-bubble assistant">{error}</div> : null}
      </div>

      <form className="chat-input" onSubmit={handleSubmit}>
        <textarea
          placeholder="Pregunta algo sobre el informe..."
          value={input}
          onChange={(event) => setInput(event.target.value)}
        />
        <button className="button" type="submit" disabled={loading}>
          Enviar
        </button>
      </form>
    </>
  );
}
