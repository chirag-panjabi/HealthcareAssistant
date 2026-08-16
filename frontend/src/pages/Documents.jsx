import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import StampBadge from "../components/StampBadge";
import { useAuth } from "../context/AuthContext";
import { api, getFileUrl } from "../api/client";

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
  const navigate = useNavigate();
  const { user } = useAuth();
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState("all");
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
      const newDoc = await api.uploadDocument(file);
      if (newDoc && newDoc.id) {
        navigate(`/documents/${newDoc.id}`);
      } else {
        await load();
      }
    } catch (err) {
      setError(err.message || "Upload failed. Please upload a valid JPG, PNG, WEBP, or PDF file.");
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    upload(e.dataTransfer.files?.[0]);
  };

  const onDelete = async (id, e) => {
    e?.stopPropagation();
    if (!confirm("Are you sure you want to delete this document? This cannot be undone.")) return;
    try {
      await api.deleteDocument(id);
      setDocs((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      setError(err.message || "Failed to delete document.");
    }
  };

  // Stats calculation
  const totalCount = docs.length;
  const prescriptionCount = docs.filter(
    (d) => (d.document_category || "").toLowerCase() === "prescription" || !d.document_category
  ).length;
  const reportCount = docs.filter(
    (d) => (d.document_category || "").toLowerCase().includes("report")
  ).length;
  const completedCount = docs.filter((d) => d.status === "COMPLETED").length;

  // Filtered documents
  const filteredDocs = useMemo(() => {
    return docs.filter((doc) => {
      // Search match
      const q = searchQuery.toLowerCase();
      const nameMatch = (doc.document_name || "").toLowerCase().includes(q);
      const catMatch = (doc.document_category || "").toLowerCase().includes(q);
      const doctorMatch = (doc.structured_data?.doctor_or_hospital || "").toLowerCase().includes(q);
      const matchesSearch = !q || nameMatch || catMatch || doctorMatch;

      if (!matchesSearch) return false;

      // Tab filter
      if (activeFilter === "all") return true;
      if (activeFilter === "prescriptions") {
        return (doc.document_category || "").toLowerCase() === "prescription" || !doc.document_category;
      }
      if (activeFilter === "reports") {
        return (doc.document_category || "").toLowerCase().includes("report");
      }
      if (activeFilter === "completed") {
        return doc.status === "COMPLETED";
      }
      if (activeFilter === "pending") {
        return doc.status !== "COMPLETED";
      }
      return true;
    });
  }, [docs, searchQuery, activeFilter]);

  return (
    <div className="doc-detail-page">
      {/* Top Header Row with Title and Stats Bar */}
      <div className="docs-header-row">
        <div>
          <div className="page-eyebrow">01 &middot; Your file</div>
          <h1 style={{ margin: 0, fontSize: 32 }}>Medical Documents</h1>
          <p className="page-sub" style={{ margin: "6px 0 0" }}>
            Prescriptions, reports, and doctor notes kept safely together with AI explanations in your local language.
          </p>

          <div className="docs-stats-bar">
            <span className="stat-chip">📁 {totalCount} Total Documents</span>
            <span className="stat-chip">💊 {prescriptionCount} Prescriptions</span>
            {reportCount > 0 && <span className="stat-chip">🧪 {reportCount} Lab Reports</span>}
            <span className="stat-chip active-lang">
              🌐 Language: {user?.language_preference || "Hindi"}
            </span>
          </div>
        </div>

        <button
          className="btn-upload-primary"
          type="button"
          onClick={() => fileInput.current?.click()}
          disabled={uploading}
        >
          <span>{uploading ? "Uploading\u2026" : "+ Upload New Document"}</span>
        </button>
      </div>

      {error && <div className="form-error" style={{ marginBottom: 20 }}>{error}</div>}

      {/* Modern Compact Upload Card / Dropzone */}
      <div
        className={`upload-card${dragActive ? " is-active" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={onDrop}
      >
        <div className="upload-card-left">
          <div className="upload-icon-circle">📄</div>
          <div className="upload-card-text">
            <h3>{uploading ? "Uploading & saving document\u2026" : "Drag and drop your prescription or report here"}</h3>
            <p>Our Multimodal AI reads doctor handwriting and translates it into your local rural dialect.</p>
            <div className="upload-format-pills">
              <span className="format-pill">JPG</span>
              <span className="format-pill">PNG</span>
              <span className="format-pill">WEBP</span>
              <span className="format-pill">PDF</span>
              <span className="format-pill">Up to 20MB</span>
            </div>
          </div>
        </div>

        <button
          className="btn-secondary"
          type="button"
          style={{ padding: "10px 20px", fontWeight: 600 }}
          onClick={() => fileInput.current?.click()}
          disabled={uploading}
        >
          {uploading ? "Uploading\u2026" : "Browse Files"}
        </button>

        <input
          ref={fileInput}
          type="file"
          accept="image/*,.jpeg,.jpg,.png,.webp,.pdf"
          hidden
          onChange={(e) => upload(e.target.files?.[0])}
        />
      </div>

      {/* Filter & Search Bar */}
      <div className="docs-filter-bar">
        <div className="filter-tabs">
          <button
            className={`filter-tab-btn ${activeFilter === "all" ? "active" : ""}`}
            onClick={() => setActiveFilter("all")}
          >
            All ({totalCount})
          </button>
          <button
            className={`filter-tab-btn ${activeFilter === "prescriptions" ? "active" : ""}`}
            onClick={() => setActiveFilter("prescriptions")}
          >
            Prescriptions ({prescriptionCount})
          </button>
          {reportCount > 0 && (
            <button
              className={`filter-tab-btn ${activeFilter === "reports" ? "active" : ""}`}
              onClick={() => setActiveFilter("reports")}
            >
              Lab Reports ({reportCount})
            </button>
          )}
          <button
            className={`filter-tab-btn ${activeFilter === "completed" ? "active" : ""}`}
            onClick={() => setActiveFilter("completed")}
          >
            Analyzed ({completedCount})
          </button>
        </div>

        <div className="search-input-wrap">
          <span className="search-icon-inside">🔍</span>
          <input
            className="search-input"
            type="text"
            placeholder="Search documents or doctors\u2026"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
      </div>

      {/* Documents Grid */}
      {loading ? (
        <div className="empty-state" style={{ padding: "60px 0" }}>
          Loading your medical documents&hellip;
        </div>
      ) : filteredDocs.length === 0 ? (
        <div className="empty-state">
          {searchQuery || activeFilter !== "all" ? (
            <div>
              <h3>No documents matching your filter</h3>
              <p>Try clearing your search query or selecting "All".</p>
              <button
                className="btn-secondary"
                style={{ marginTop: 12 }}
                onClick={() => {
                  setSearchQuery("");
                  setActiveFilter("all");
                }}
              >
                Clear Filters
              </button>
            </div>
          ) : (
            <div>
              <h3>No documents yet</h3>
              <p>Upload your first medical prescription or lab report above to get started.</p>
            </div>
          )}
        </div>
      ) : (
        <div className="doc-grid">
          {filteredDocs.map((doc) => {
            const isCompleted = doc.status === "COMPLETED";
            const fileUrl = getFileUrl(doc.file);
            const isImage = /\.(jpeg|jpg|png|webp)$/i.test(doc.file || doc.document_name);
            const structured = doc.structured_data || {};
            const doctorName = structured.doctor_or_hospital;

            return (
              <div
                className="doc-card-rich"
                key={doc.id}
                onClick={() => navigate(`/documents/${doc.id}`)}
                style={{ cursor: "pointer" }}
              >
                {/* Visual Thumbnail Banner */}
                <div className="doc-card-thumb">
                  {fileUrl && isImage ? (
                    <img className="doc-card-img" src={fileUrl} alt={doc.document_name} />
                  ) : (
                    <div className="doc-card-no-img">
                      <span style={{ fontSize: 36 }}>📋</span>
                      <span>{doc.document_category || "Medical Document"}</span>
                    </div>
                  )}
                  <div className="doc-card-thumb-overlay">
                    <span>✨ Open Full View &rarr;</span>
                  </div>
                </div>

                {/* Card Body Content */}
                <div className="doc-card-body">
                  <div className="doc-card-badges">
                    <StampBadge live={isCompleted}>
                      {doc.document_category || (isCompleted ? "Prescription" : "On file")}
                    </StampBadge>
                    <span className={`status-pill status-${(doc.status || "pending").toLowerCase()}`}>
                      {doc.status || "PENDING"}
                    </span>
                  </div>

                  <div className="doc-card-title" title={doc.document_name}>
                    {doc.document_name}
                  </div>

                  <div className="doc-card-meta">
                    {doctorName ? (
                      <span style={{ color: "var(--teal-deep)", fontWeight: 600 }}>
                        🩺 {doctorName} &middot;{" "}
                      </span>
                    ) : null}
                    {formatDate(doc.uploaded_at)}
                  </div>

                  {/* AI Explanation Snippet */}
                  {doc.translated_explanation || doc.simplified_explanation ? (
                    <div className="doc-card-snippet">
                      {doc.translated_explanation || doc.simplified_explanation}
                    </div>
                  ) : null}

                  {/* Card Footer Actions */}
                  <div className="doc-card-footer">
                    <button
                      className="btn-ai-explain"
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        navigate(`/documents/${doc.id}`);
                      }}
                    >
                      {isCompleted ? "✨ View Explanation" : "✨ Explain with AI"}
                    </button>

                    <div style={{ display: "flex", gap: "6px" }}>
                      {fileUrl && (
                        <a
                          className="icon-btn"
                          href={fileUrl}
                          target="_blank"
                          rel="noreferrer"
                          title="Open Original"
                          onClick={(e) => e.stopPropagation()}
                        >
                          🔍
                        </a>
                      )}
                      <button
                        className="icon-btn"
                        type="button"
                        title="Delete Document"
                        onClick={(e) => onDelete(doc.id, e)}
                      >
                        🗑️
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
