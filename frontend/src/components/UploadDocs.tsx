import { useState } from "react";

export function UploadDocs({
  status,
  onUpload,
}: {
  status: string | null;
  onUpload: (files: File[]) => void;
}) {
  const [files, setFiles] = useState<File[]>([]);

  return (
    <section className="upload-box">
      <h3>Upload docs</h3>
      <input
        type="file"
        accept=".pdf,.txt"
        multiple
        onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
      />
      <button
        className="button"
        type="button"
        disabled={files.length === 0}
        onClick={() => files.length > 0 && onUpload(files)}
      >
        Subir
      </button>
      {status ? <p className="status">{status}</p> : null}
    </section>
  );
}
