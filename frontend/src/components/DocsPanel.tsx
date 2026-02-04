import type { DocumentInfo } from "../lib/types";

type Props = {
  docs: DocumentInfo[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
  onDelete: (doc: DocumentInfo) => void;
};

function formatDate(value?: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

export function DocsPanel({ docs, loading, error, onRefresh, onDelete }: Props) {
  return (
    <section className="docs-panel">
      <div className="docs-panel-header">
        <h3>Documentos</h3>
        <button className="ghost" onClick={onRefresh} disabled={loading}>
          {loading ? "Cargando..." : "Refrescar"}
        </button>
      </div>
      {error ? <p className="error-text">{error}</p> : null}
      {docs.length === 0 ? (
        <p className="muted">No hay documentos indexados.</p>
      ) : (
        <ul className="docs-list">
          {docs.map((doc) => (
            <li key={doc.document_id} className="docs-item">
              <div className="docs-meta">
                <div className="docs-title">{doc.file_name}</div>
                <div className="docs-sub">
                  <span>{formatDate(doc.extracted_at_utc)}</span>
                  <span>{doc.total_pages ?? "—"} pags</span>
                </div>
              </div>
              <button className="danger" onClick={() => onDelete(doc)}>
                Borrar
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
