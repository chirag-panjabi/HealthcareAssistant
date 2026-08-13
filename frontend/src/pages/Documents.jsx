import { useCallback, useEffect, useRef, useState } from "react";
import StampBadge from "../components/StampBadge";
import { api } from "../api/client";

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const fileInput = useRef(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listDocuments();
      setDocs(Array.isArray(data) ? data : data.results || []);
    } catch (err) {
      setError(err.message || "Couldn't load your documents.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const upload = async (file) => {
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      await api.uploadDocument(file);
      await load();
    } catch (err) {
      setError(err.message || "Upload failed. Only JPG and PNG images are supported right now.");
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    upload(e.dataTransfer.files?.[0]);
  };

  const onDelete = async (id) => {
    if (!confirm("Delete this document? This can't be undone.")) return;
    await api.deleteDocument(id);
    setDocs((prev) => prev.filter((d) => d.id !== id));
  };

  return (
    <div>
      <div className="page-header">
        <div className="page-eyebrow">01 &middot; Your file</div>
        <h1>Documents</h1>
        <p className="page-sub">
          Prescriptions, reports, and scans, kept together. JPG or PNG for now &mdash;
          more formats are on the way.
        </p>
      </div>

      {error && <div className="form-error">{error}</div>}

      <div
        className={`upload-drop${dragActive ? " is-active" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={onDrop}
      >
        <p>{uploading ? "Uploading\u2026" : "Drag a document here, or"}</p>
        <button
          className="btn-secondary"
          type="button"
          onClick={() => fileInput.current?.click()}
          disabled={uploading}
        >
          Choose a file
        </button>
        <input
          ref={fileInput}
          type="file"
          accept="image/jpeg,image/png"
          hidden
          onChange={(e) => upload(e.target.files?.[0])}
        />
      </div>

      {loading ? (
        <p className="page-sub">Loading your documents\u2026</p>
      ) : docs.length === 0 ? (
        <div className="empty-state">No documents yet. Upload your first one above.</div>
      ) : (
        <div className="doc-grid">
          {docs.map((doc) => (
            <div className="doc-card" key={doc.id}>
              <div className="doc-tab" />
              <StampBadge live>On file</StampBadge>
              <div className="doc-name">{doc.document_name}</div>
              <div className="doc-meta">
                {doc.document_type} &middot; {formatDate(doc.uploaded_at)}
              </div>
              <div className="doc-card-actions">
                {doc.file && (
                  <a className="icon-btn" href={doc.file} target="_blank" rel="noreferrer">
                    View
                  </a>
                )}
                <button className="icon-btn" onClick={() => onDelete(doc.id)}>
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
