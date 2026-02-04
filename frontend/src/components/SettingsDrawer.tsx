export function SettingsDrawer({
  topK,
  minScore,
  onTopKChange,
  onMinScoreChange,
}: {
  topK: number;
  minScore: number | "";
  onTopKChange: (value: number) => void;
  onMinScoreChange: (value: number | "") => void;
}) {
  return (
    <section className="meta-grid">
      <h3>Settings</h3>
      <label className="field">
        Top K
        <input
          type="number"
          min={1}
          max={20}
          value={topK}
          onChange={(event) => onTopKChange(Number(event.target.value))}
        />
      </label>
      <label className="field">
        Umbral (score)
        <input
          type="number"
          step="0.01"
          placeholder="Opcional"
          value={minScore}
          onChange={(event) =>
            onMinScoreChange(event.target.value === "" ? "" : Number(event.target.value))
          }
        />
      </label>
      <p className="status">Si activas el umbral, solo pasan chunks con score mayor o igual.</p>
    </section>
  );
}
