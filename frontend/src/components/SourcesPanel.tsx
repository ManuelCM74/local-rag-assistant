import type { ChatSource } from "../lib/types";

export function SourcesPanel({ sources }: { sources: ChatSource[] }) {
  return (
    <section>
      <h3>Sources</h3>
      <div className="sources-list">
        {sources.length === 0 ? (
          <p className="status">Aun no hay fuentes.</p>
        ) : (
          sources.map((source) => (
            <div className="source-card" key={source.source_id}>
              <div className="source-title">{source.title}</div>
              <div className="source-snippet">{source.snippet}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
