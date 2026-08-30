import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StampBadge from "../components/StampBadge";
import VoicePlayer from "../components/VoicePlayer";
import { useAuth } from "../context/AuthContext";
import { api, getFileUrl } from "../api/client";
import { generateMedicationSpeechText } from "../utils/speechUtils";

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

function renderFormattedExplanation(text, activeChunkIndex = -1) {
  if (!text) return null;

  const paragraphs = text.split("\n\n");
  let globalLineCount = 0;

  return paragraphs.map((p, pIdx) => {
    const lines = p.split("\n");
    return (
      <div key={pIdx} className="explanation-para" style={{ marginBottom: "16px" }}>
        {lines.map((line, lIdx) => {
          const currentLineIndex = globalLineCount++;
          const isCurrentlyReading = activeChunkIndex === currentLineIndex;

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
              className={`explanation-line ${isBullet || isNumbered ? "is-list-item" : ""} ${
                isCurrentlyReading ? "is-reading-active" : ""
              }`}
              style={{
                paddingLeft: isBullet || isNumbered ? "14px" : "8px",
                marginBottom: "6px",
                lineHeight: "1.7",
                borderRadius: "4px",
                transition: "background-color 200ms ease, color 200ms ease",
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

  // Translation cache dictionary { [lang]: translatedText }
  const [translationCache, setTranslationCache] = useState({});

  // Active speech sentence index for read-along highlighting
  const [activeSpeechChunk, setActiveSpeechChunk] = useState(-1);

  // Image viewer tools (Rotation, Zoom, Lightbox)
  const [imageRotation, setImageRotation] = useState(0);
  const [imageZoom, setImageZoom] = useState(1.0);
  const [lightboxOpen, setLightboxOpen] = useState(false);

  // Daily dose compliance log for today
  const todayKey = new Date().toISOString().slice(0, 10);
  const [doseLog, setDoseLog] = useState({});

  const loadDocument = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getDocument(id);
      setDoc(data);
      const activeLang = data.translated_language || user?.language_preference || "Hindi";
      setSelectedLang(activeLang);

      // Seed translation cache
      if (data.translated_explanation) {
        setTranslationCache((prev) => ({
          ...prev,
          [activeLang]: data.translated_explanation,
        }));
      }

      // Load saved dose tracker from localStorage
      try {
        const saved = localStorage.getItem(`ha_doses_${id}_${todayKey}`);
        if (saved) setDoseLog(JSON.parse(saved));
      } catch {
        // ignore localStorage error
      }
    } catch (err) {
      setError(err.message || "Failed to load the document.");
    } finally {
      setLoading(false);
    }
  }, [id, user?.language_preference, todayKey]);

  useEffect(() => {
    loadDocument();
  }, [loadDocument]);

  // Handle ESC key for image lightbox
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === "Escape") setLightboxOpen(false);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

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
      if (updated.translated_explanation) {
        setTranslationCache((prev) => ({
          ...prev,
          [updated.translated_language || lang]: updated.translated_explanation,
        }));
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

    // Check instant cache first (0ms latency, zero API quota)
    if (translationCache[newLang]) {
      setDoc((prev) => ({
        ...prev,
        translated_explanation: translationCache[newLang],
        translated_language: newLang,
      }));
      return;
    }

    setTranslating(true);
    try {
      const updated = await api.translateDocument(id, newLang);
      setDoc(updated);
      setTranslationCache((prev) => ({
        ...prev,
        [newLang]: updated.translated_explanation,
      }));
    } catch (err) {
      setError(err.message || "Failed to translate explanation.");
    } finally {
      setTranslating(false);
    }
  };

  const toggleDose = (medIdx, slot) => {
    const key = `${medIdx}_${slot}`;
    const updated = { ...doseLog, [key]: !doseLog[key] };
    setDoseLog(updated);
    try {
      localStorage.setItem(`ha_doses_${id}_${todayKey}`, JSON.stringify(updated));
    } catch {
      // ignore localStorage
    }
  };

  const [syncingReminders, setSyncingReminders] = useState(false);

  const handleSyncToReminders = async () => {
    setSyncingReminders(true);
    setError("");
    try {
      await api.syncMedicationsFromDocument(id);
      navigate("/reminders");
    } catch (err) {
      setError(err.message || "Failed to sync medications to reminders.");
      setSyncingReminders(false);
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

  const rotateImage = () => {
    setImageRotation((prev) => (prev + 90) % 360);
  };

  const zoomIn = () => {
    setImageZoom((prev) => Math.min(prev + 0.25, 2.5));
  };

  const zoomOut = () => {
    setImageZoom((prev) => Math.max(prev - 0.25, 0.75));
  };

  const resetImageTransform = () => {
    setImageRotation(0);
    setImageZoom(1.0);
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
      {/* Top Breadcrumb & Navigation Bar (Hidden in Print) */}
      <div className="doc-detail-topbar no-print">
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

        <div className="doc-detail-actions no-print">
          {isCompleted && (
            <Link
              className="btn-ai-explain"
              style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "6px" }}
              to={`/understand?docId=${doc.id}&docName=${encodeURIComponent(doc.document_name)}`}
              title="Ask clinical or dosage questions about this prescription"
            >
              <span>💬 Ask AI Assistant</span>
            </Link>
          )}
          {isCompleted && medications.length > 0 && (
            <button
              className="btn-secondary"
              type="button"
              onClick={handleSyncToReminders}
              disabled={syncingReminders}
              title="Add all medicines from this prescription into your daily reminders"
            >
              ⏰ {syncingReminders ? "Syncing..." : "Add to Reminders"}
            </button>
          )}
          {isCompleted && (
            <button
              className="btn-secondary"
              type="button"
              onClick={() => window.print()}
              title="Print 1-page prescription pass for pharmacy or caregiver"
            >
              🖨️ Print Pass
            </button>
          )}
          {fileUrl && (
            <button
              className="btn-secondary"
              type="button"
              onClick={() => setLightboxOpen(true)}
            >
              🔍 Inspect Scan
            </button>
          )}
          <button className="btn-danger-outline" type="button" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </div>

      {/* Branded Header for Print Mode Only */}
      <div className="print-only-header">
        <h2>🏥 Healthcare Assistant — Patient Prescription Pass</h2>
        <p>Translated for easy patient understanding &middot; Generated on {new Date().toLocaleDateString()}</p>
        <hr style={{ margin: "10px 0 16px", borderColor: "#ccc" }} />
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
          {/* Left Column: Image Preview Studio & Clinical Meta */}
          <aside className="doc-detail-sidebar no-print">
            <div className="doc-preview-card">
              {/* Interactive Image Control Toolbar */}
              {fileUrl && (
                <div className="img-toolbar">
                  <button className="btn-tool" type="button" onClick={rotateImage} title="Rotate 90 degrees clockwise">
                    ↻ Rotate
                  </button>
                  <button className="btn-tool" type="button" onClick={zoomIn} title="Zoom In">
                    + Zoom
                  </button>
                  <button className="btn-tool" type="button" onClick={zoomOut} title="Zoom Out">
                    - Zoom
                  </button>
                  {(imageRotation !== 0 || imageZoom !== 1.0) && (
                    <button className="btn-tool" type="button" onClick={resetImageTransform} title="Reset view">
                      ↺ Reset
                    </button>
                  )}
                  <button className="btn-tool" type="button" onClick={() => setLightboxOpen(true)} title="Open Fullscreen Lightbox">
                    ⛶ Full
                  </button>
                </div>
              )}

              <div className="doc-preview-img-wrap">
                {fileUrl ? (
                  <div
                    style={{
                      transform: `rotate(${imageRotation}deg) scale(${imageZoom})`,
                      transformOrigin: "center center",
                      transition: "transform 180ms ease",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      width: "100%",
                    }}
                  >
                    <img
                      className="doc-preview-img"
                      src={fileUrl}
                      alt={doc.document_name}
                      onClick={() => setLightboxOpen(true)}
                      title="Click to open fullscreen"
                    />
                  </div>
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

              {isCompleted && (
                <Link
                  className="btn-secondary"
                  style={{
                    display: "block",
                    textAlign: "center",
                    textDecoration: "none",
                    width: "100%",
                    marginTop: "10px",
                    fontSize: "13px",
                    background: "var(--teal-faint)",
                    borderColor: "var(--teal)",
                    color: "var(--teal-deep)",
                    fontWeight: 600,
                  }}
                  to={`/understand?docId=${doc.id}&docName=${encodeURIComponent(doc.document_name)}`}
                >
                  💬 Ask AI Assistant &rarr;
                </Link>
              )}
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

                <div className="lang-selector-group no-print">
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
                <>
                  <div className="no-print">
                    <VoicePlayer
                      text={doc.translated_explanation || doc.simplified_explanation}
                      language={doc.translated_language || selectedLang}
                      label={`🔊 Listen in ${doc.translated_language || selectedLang}`}
                      onChunkChange={(idx) => setActiveSpeechChunk(idx)}
                    />
                  </div>
                  <div className="explanation-text">
                    {renderFormattedExplanation(
                      doc.translated_explanation || doc.simplified_explanation,
                      activeSpeechChunk
                    )}
                  </div>
                </>
              )}
            </div>

            {/* Structured Medications Timetable with Daily Dose Ticker */}
            {medications.length > 0 && (
              <section style={{ marginTop: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, margin: "16px 0 10px" }}>
                  <div>
                    <h3 className="med-section-title" style={{ margin: 0 }}>
                      <span>💊 Prescribed Medicines & Daily Schedule</span>
                    </h3>
                    <span className="no-print" style={{ fontSize: "12px", color: "var(--ink-soft)" }}>
                      Today's Dose Tracker &middot; Tap doses to mark as taken
                    </span>
                  </div>

                  <div className="no-print" style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                    <button
                      className="btn-secondary"
                      type="button"
                      onClick={handleSyncToReminders}
                      disabled={syncingReminders}
                      style={{ fontSize: "12px", padding: "6px 12px" }}
                    >
                      ⏰ {syncingReminders ? "Syncing..." : "Add to Reminders"}
                    </button>
                    <VoicePlayer
                      text={generateMedicationSpeechText(medications, doc.translated_language || selectedLang)}
                      language={doc.translated_language || selectedLang}
                      label="🔊 Read Schedule Aloud"
                      compact={true}
                    />
                  </div>
                </div>

                <div className="med-grid">
                  {medications.map((med, idx) => (
                    <div className="med-card" key={idx}>
                      <div className="med-card-header">
                        <span className="med-name">{med.name}</span>
                        {med.dosage && <span className="med-dosage">{med.dosage}</span>}
                      </div>

                      {/* Interactive Daily Dose Checklist */}
                      <div className="med-timing-row">
                        {med.timing?.morning && (
                          <button
                            className={`dose-check-btn ${doseLog[`${idx}_morning`] ? "is-taken" : ""}`}
                            type="button"
                            onClick={() => toggleDose(idx, "morning")}
                            title="Click to toggle taken status for Morning"
                          >
                            <span>☀️ Morning</span>
                            <span>{doseLog[`${idx}_morning`] ? "✓ Taken" : "+ Take"}</span>
                          </button>
                        )}
                        {med.timing?.afternoon && (
                          <button
                            className={`dose-check-btn ${doseLog[`${idx}_afternoon`] ? "is-taken" : ""}`}
                            type="button"
                            onClick={() => toggleDose(idx, "afternoon")}
                            title="Click to toggle taken status for Afternoon"
                          >
                            <span>🌤️ Afternoon</span>
                            <span>{doseLog[`${idx}_afternoon`] ? "✓ Taken" : "+ Take"}</span>
                          </button>
                        )}
                        {med.timing?.night && (
                          <button
                            className={`dose-check-btn ${doseLog[`${idx}_night`] ? "is-taken" : ""}`}
                            type="button"
                            onClick={() => toggleDose(idx, "night")}
                            title="Click to toggle taken status for Night"
                          >
                            <span>🌙 Night</span>
                            <span>{doseLog[`${idx}_night`] ? "✓ Taken" : "+ Take"}</span>
                          </button>
                        )}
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

                      {med.expected_effects && (
                        <div className="med-effects-snippet" style={{ fontSize: "12px", color: "#065f46", background: "#f0fdf4", padding: "6px 8px", borderRadius: "4px", marginTop: "4px" }}>
                          ✨ <strong>Effects & Benefits:</strong> {med.expected_effects}
                        </div>
                      )}

                      {med.possible_side_effects && (
                        <div className="med-side-effects-snippet" style={{ fontSize: "11.5px", color: "#92400e", background: "#fef3c7", padding: "4px 8px", borderRadius: "4px", marginTop: "4px" }}>
                          ℹ️ <strong>Expected Bodily Effects:</strong> {med.possible_side_effects}
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {structured.medication_effects_summary && (
                  <div className="med-effects-summary-card" style={{ background: "#f0fdf4", border: "1px solid #bbf7d0", padding: "14px 18px", borderRadius: "var(--radius-md)", marginTop: "16px" }}>
                    <h4 style={{ color: "#065f46", margin: "0 0 6px", display: "flex", alignItems: "center", gap: "6px", fontSize: "14px" }}>
                      <span>✨ Expected Healing Effects & Recovery Relief</span>
                    </h4>
                    {Array.isArray(structured.medication_effects_summary) ? (
                      <ul style={{ margin: 0, paddingLeft: 20, color: "#065f46", fontSize: "13px" }}>
                        {structured.medication_effects_summary.map((eff, i) => (
                          <li key={i}>{eff}</li>
                        ))}
                      </ul>
                    ) : (
                      <p style={{ margin: 0, color: "#065f46", fontSize: "13px" }}>{structured.medication_effects_summary}</p>
                    )}
                  </div>
                )}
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

            {/* Raw Transcribed OCR Text (Hidden in Print) */}
            {doc.raw_text && (
              <details className="raw-text-accordion no-print" style={{ marginTop: 12 }}>
                <summary>View Raw Transcribed Document Text</summary>
                <div className="raw-text-content">{doc.raw_text}</div>
              </details>
            )}
          </main>
        </div>
      )}

      {/* Fullscreen Lightbox Modal */}
      {lightboxOpen && fileUrl && (
        <div className="lightbox-overlay" onClick={() => setLightboxOpen(false)}>
          <div className="lightbox-content" onClick={(e) => e.stopPropagation()}>
            <div className="lightbox-header">
              <span style={{ fontWeight: 600, color: "#fff" }}>{doc.document_name}</span>
              <div style={{ display: "flex", gap: 8 }}>
                <button className="btn-tool" type="button" onClick={rotateImage}>
                  ↻ Rotate ({imageRotation}°)
                </button>
                <button className="btn-tool" type="button" onClick={zoomIn}>
                  + Zoom
                </button>
                <button className="btn-tool" type="button" onClick={zoomOut}>
                  - Zoom
                </button>
                <button
                  className="btn-tool"
                  style={{ background: "var(--stamp)", color: "#fff" }}
                  type="button"
                  onClick={() => setLightboxOpen(false)}
                >
                  ✕ Close (ESC)
                </button>
              </div>
            </div>
            <div className="lightbox-body">
              <img
                src={fileUrl}
                alt={doc.document_name}
                style={{
                  transform: `rotate(${imageRotation}deg) scale(${imageZoom})`,
                  transition: "transform 180ms ease",
                  maxHeight: "80vh",
                  maxWidth: "90vw",
                  objectFit: "contain",
                }}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
