import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StampBadge from "../components/StampBadge";
import { useAuth } from "../context/AuthContext";
import { api, getFileUrl } from "../api/client";

const REGIONAL_LANGUAGES = [
  { code: "Hindi", label: "Hindi (हिन्दी)" },
  { code: "Marathi", label: "Marathi (मराठी)" },
  { code: "Gujarati", label: "Gujarati (ગુજરાતી)" },
  { code: "Bengali", label: "Bengali (বাংলা)" },
  { code: "Telugu", label: "Telugu (తెలుగు)" },
  { code: "Tamil", label: "Tamil (தமிழ்)" },
  { code: "Kannada", label: "Kannada (ಕನ್ನಡ)" },
  { code: "Malayalam", label: "Malayalam (മലയാളം)" },
  { code: "Punjabi", label: "Punjabi (ਪੰਜਾਬੀ)" },
  { code: "Bhojpuri", label: "Bhojpuri (भोजपुरी)" },
  { code: "Odia", label: "Odia (ଓଡ଼ିଆ)" },
  { code: "Assamese", label: "Assamese (অসমীয়া)" },
  { code: "Urdu", label: "Urdu (اردو)" },
  { code: "English", label: "English" },
  { code: "Spanish", label: "Spanish (Español)" },
];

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

function formatFoodInstruction(inst) {
  switch (inst) {
    case "before_food":
      return "🍽️ Before meals (खाली पेट / खाने से पहले)";
    case "after_food":
      return "🍽️ After meals (खाने के बाद)";
    case "with_food":
      return "🍽️ With food (खाने के साथ)";
    default:
      return "🍽️ Anytime (किसी भी समय)";
  }
}

function renderFormattedExplanation(text) {
  if (!text) return null;

  const paragraphs = text.split("\n\n");
  return paragraphs.map((p, pIdx) => {
    const lines = p.split("\n");
    return (
      <div key={pIdx} className="explanation-para" style={{ marginBottom: "16px" }}>
        {lines.map((line, lIdx) => {
          const parts = [];
          const regex = /\*\*(.*?)\*\*/g;
          let lastIndex = 0;
          let match;
          while ((match = regex.exec(line)) !== null) {
            if (match.index > lastIndex) {
              parts.push(line.substring(lastIndex, match.index));
            }
            parts.push(
              <strong key={match.index} className="explanation-highlight">
                {match[1]}
              </strong>
            );
            lastIndex = regex.lastIndex;
          }
          if (lastIndex < line.length) {
            parts.push(line.substring(lastIndex));
          }

          const isBullet = line.trim().startsWith("- ") || line.trim().startsWith("* ");
          const isNumbered = /^\d+\.\s/.test(line.trim());

          return (
            <div
              key={lIdx}
              className={`explanation-line ${isBullet || isNumbered ? "is-list-item" : ""}`}
              style={{
                paddingLeft: isBullet || isNumbered ? "14px" : "0",
                marginBottom: "6px",
                lineHeight: "1.7",
              }}
            >
              {parts.length > 0 ? parts : line}
            </div>
          );
        })}
      </div>
    );
  });
}

export default function DocumentDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [doc, setDoc] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedLang, setSelectedLang] = useState(user?.language_preference || "Hindi");
  const [analyzing, setAnalyzing] = useState(false);
  const [translating, setTranslating] = useState(false);

  const loadDocument = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getDocument(id);
      setDoc(data);
      if (data.translated_language) {
        setSelectedLang(data.translated_language);
      }
    } catch (err) {
      setError(err.message || "Failed to load the document.");
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDocument();
  }, [loadDocument]);

  const handleAnalyze = async (langToUse) => {
    const lang = langToUse || selectedLang;
    setAnalyzing(true);
    setError("");
    try {
      const updated = await api.processDocument(id, lang);
      setDoc(updated);
      if (updated.translated_language) {
        setSelectedLang(updated.translated_language);
      }
    } catch (err) {
      setError(err.message || "Failed to analyze document with AI.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleLanguageChange = async (newLang) => {
    setSelectedLang(newLang);
    setError("");

    if (!doc || doc.status !== "COMPLETED") {
      await handleAnalyze(newLang);
      return;
    }

    setTranslating(true);
    try {
      const updated = await api.translateDocument(id, newLang);
      setDoc(updated);
    } catch (err) {
      setError(err.message || "Failed to translate explanation.");
    } finally {
      setTranslating(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this document? This cannot be undone.")) return;
    try {
      await api.deleteDocument(id);
      navigate("/documents");
    } catch (err) {
      setError(err.message || "Failed to delete document.");
    }
  };

  if (loading) {
    return (
      <div className="doc-detail-page">
        <div className="back-bar">
          <Link to="/documents" className="back-link">
            &larr; Back to Documents
          </Link>
        </div>
        <div className="empty-state" style={{ padding: "60px 0" }}>
          Loading document details&hellip;
        </div>
      </div>
    );
  }

  if (!doc) {
    return (
      <div className="doc-detail-page">
        <div className="back-bar">
          <Link to="/documents" className="back-link">
            &larr; Back to Documents
          </Link>
        </div>
        <div className="form-error" style={{ margin: "20px 0" }}>
          {error || "Document not found."}
        </div>
        <button className="btn-secondary" onClick={() => navigate("/documents")}>
          Return to Documents List
        </button>
      </div>
    );
  }

  const structured = doc.structured_data || {};
  const medications = structured.medications || [];
  const doctorAdvice = structured.doctor_advice || [];
  const warnings = structured.precautions_and_warnings || [];
  const isCompleted = doc.status === "COMPLETED";
  const fileUrl = getFileUrl(doc.file);

  return (
    <div className="doc-detail-page">
      {/* Top Breadcrumb & Navigation Bar */}
      <div className="doc-detail-topbar">
        <Link to="/documents" className="back-link">
          &larr; Back to Documents
        </Link>
        <div className="breadcrumb-trail">
          <span>01 &middot; Your file</span>
          <span>/</span>
          <Link to="/documents">Documents</Link>
          <span>/</span>
          <span className="breadcrumb-current">{doc.document_name}</span>
        </div>
      </div>

      {/* Main Page Header */}
      <div className="doc-detail-header">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap", marginBottom: 6 }}>
            <StampBadge live={isCompleted}>
              {doc.document_category || "Prescription"}
            </StampBadge>
            <span className={`status-pill status-${(doc.status || "pending").toLowerCase()}`}>
              {doc.status || "PENDING"}
            </span>
          </div>
          <h1 className="doc-detail-title">{doc.document_name}</h1>
          <p className="page-sub" style={{ margin: "4px 0 0" }}>
            Uploaded on {formatDate(doc.uploaded_at)} &middot; {doc.document_type}
          </p>
        </div>

        <div className="doc-detail-actions">
          {fileUrl && (
            <a className="btn-secondary" href={fileUrl} target="_blank" rel="noreferrer">
              🔍 Open Full Resolution
            </a>
          )}
          <button className="btn-danger-outline" type="button" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </div>

      {error && <div className="form-error" style={{ marginBottom: 20 }}>{error}</div>}

      {/* Unanalyzed / Pending State */}
      {!isCompleted && (
        <div className="card" style={{ textAlign: "center", padding: "48px 24px", margin: "20px 0" }}>
          <div className="brand-mark" style={{ margin: "0 auto 16px", width: 44, height: 44, fontSize: 20 }}>
            ✨
          </div>
          <h2>Explain this document with AI</h2>
          <p className="page-sub" style={{ maxWidth: "56ch", margin: "10px auto 24px" }}>
            Our AI reads handwriting, translates medical jargon, extracts medicine timetables,
            and provides a clear explanation in your local/rural language.
          </p>

          <div style={{ display: "inline-flex", gap: "12px", alignItems: "center", flexWrap: "wrap", justifyContent: "center" }}>
            <label htmlFor="init-lang-select" style={{ fontWeight: 600, color: "var(--teal-deep)" }}>
              Choose Language:
            </label>
            <select
              id="init-lang-select"
              className="lang-selector-select"
              value={selectedLang}
              onChange={(e) => setSelectedLang(e.target.value)}
              disabled={analyzing}
            >
              {REGIONAL_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>

            <button
              className="btn-ai-explain"
              style={{ padding: "10px 24px", fontSize: "14px" }}
              type="button"
              onClick={() => handleAnalyze()}
              disabled={analyzing}
            >
              {analyzing ? "Reading handwriting & analyzing\u2026" : "✨ Generate Plain-Language Explanation"}
            </button>
          </div>
        </div>
      )}

      {/* Analyzed 2-Column Full-Page Layout */}
      {isCompleted && (
        <div className="doc-detail-grid">
          {/* Left Column: Image Preview & Clinical Meta */}
          <aside className="doc-detail-sidebar">
            <div className="doc-preview-card">
              <div className="doc-preview-img-wrap">
                {fileUrl ? (
                  <a href={fileUrl} target="_blank" rel="noreferrer" title="Click to view full resolution image">
                    <img className="doc-preview-img" src={fileUrl} alt={doc.document_name} />
                  </a>
                ) : (
                  <div className="empty-state">No image preview</div>
                )}
              </div>

              <div className="doc-meta-table">
                <div className="meta-row">
                  <span className="meta-label">Category</span>
                  <span className="meta-value">{doc.document_category || "Prescription"}</span>
                </div>
                {structured.doctor_or_hospital && (
                  <div className="meta-row">
                    <span className="meta-label">Doctor / Clinic</span>
                    <span className="meta-value">{structured.doctor_or_hospital}</span>
                  </div>
                )}
                {structured.patient_name && (
                  <div className="meta-row">
                    <span className="meta-label">Patient</span>
                    <span className="meta-value">{structured.patient_name}</span>
                  </div>
                )}
                {structured.date && (
                  <div className="meta-row">
                    <span className="meta-label">Document Date</span>
                    <span className="meta-value">{structured.date}</span>
                  </div>
                )}
                {structured.diagnosis_or_findings && (
                  <div className="meta-row">
                    <span className="meta-label">Diagnosis / Finding</span>
                    <span className="meta-value">{structured.diagnosis_or_findings}</span>
                  </div>
                )}
              </div>

              <button
                className="btn-secondary"
                type="button"
                style={{ width: "100%", marginTop: "18px", fontSize: "13px" }}
                onClick={() => handleAnalyze()}
                disabled={analyzing || translating}
              >
                {analyzing ? "Re-analyzing with AI\u2026" : "🔄 Re-analyze Document"}
              </button>
            </div>
          </aside>

          {/* Right Column: Local Language Explanation & Structured Medication Cards */}
          <main className="doc-detail-main">
            {/* Rural / Local Language Plain Explanation Card */}
            <div className="explanation-card">
              <div className="explanation-card-header">
                <span className="explanation-badge">
                  🌿 Simple Explanation ({doc.translated_language || selectedLang})
                </span>

                <div className="lang-selector-group">
                  <label htmlFor="detail-lang-select">Explain in:</label>
                  <select
                    id="detail-lang-select"
                    className="lang-selector-select"
                    value={selectedLang}
                    onChange={(e) => handleLanguageChange(e.target.value)}
                    disabled={translating || analyzing}
                  >
                    {REGIONAL_LANGUAGES.map((l) => (
                      <option key={l.code} value={l.code}>
                        {l.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {translating ? (
                <div style={{ padding: "16px 0", fontStyle: "italic", color: "var(--ink-soft)" }}>
                  Translating into {selectedLang} with rural-friendly vocabulary&hellip;
                </div>
              ) : (
                <div className="explanation-text">
                  {renderFormattedExplanation(doc.translated_explanation || doc.simplified_explanation)}
                </div>
              )}
            </div>

            {/* Structured Medications Timetable */}
            {medications.length > 0 && (
              <section style={{ marginTop: 12 }}>
                <h3 className="med-section-title">
                  <span>💊 Prescribed Medicines & Daily Schedule</span>
                </h3>

                <div className="med-grid">
                  {medications.map((med, idx) => (
                    <div className="med-card" key={idx}>
                      <div className="med-card-header">
                        <span className="med-name">{med.name}</span>
                        {med.dosage && <span className="med-dosage">{med.dosage}</span>}
                      </div>

                      <div className="med-timing-row">
                        <span
                          className={`time-pill ${med.timing?.morning ? "active" : "inactive"}`}
                          title="Morning"
                        >
                          ☀️ Morning
                        </span>
                        <span
                          className={`time-pill ${med.timing?.afternoon ? "active" : "inactive"}`}
                          title="Afternoon"
                        >
                          🌤️ Afternoon
                        </span>
                        <span
                          className={`time-pill ${med.timing?.night ? "active" : "inactive"}`}
                          title="Night"
                        >
                          🌙 Night
                        </span>
                      </div>

                      {med.meal_instruction && (
                        <span className="food-pill">
                          {formatFoodInstruction(med.meal_instruction)}
                        </span>
                      )}

                      {med.duration && (
                        <div style={{ fontSize: "12.5px", color: "var(--teal-deep)" }}>
                          ⏱️ <strong>Duration:</strong> {med.duration}
                        </div>
                      )}

                      {med.purpose_or_notes && (
                        <div className="med-notes">
                          <strong>Purpose:</strong> {med.purpose_or_notes}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Side-by-side Doctor Advice & Safety Precautions */}
            {(doctorAdvice.length > 0 || warnings.length > 0) && (
              <div className="clinical-callouts-grid">
                {doctorAdvice.length > 0 && (
                  <div className="callout-box advice">
                    <h4>🩺 Doctor's Advice & Care</h4>
                    <ul>
                      {doctorAdvice.map((advice, i) => (
                        <li key={i}>{advice}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {warnings.length > 0 && (
                  <div className="callout-box warning">
                    <h4>⚠️ Important Warnings</h4>
                    <ul>
                      {warnings.map((warn, i) => (
                        <li key={i}>{warn}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {structured.follow_up && (
              <div
                style={{
                  marginTop: 12,
                  padding: "14px 18px",
                  background: "var(--paper-raised)",
                  borderRadius: "var(--radius-md)",
                  border: "1px solid var(--border)",
                  fontSize: "14px",
                  color: "var(--teal-deep)",
                }}
              >
                📅 <strong>Follow-up Visit:</strong> {structured.follow_up}
              </div>
            )}

            {/* Raw Transcribed OCR Text */}
            {doc.raw_text && (
              <details className="raw-text-accordion" style={{ marginTop: 12 }}>
                <summary>View Raw Transcribed Document Text</summary>
                <div className="raw-text-content">{doc.raw_text}</div>
              </details>
            )}
          </main>
        </div>
      )}
    </div>
  );
}
