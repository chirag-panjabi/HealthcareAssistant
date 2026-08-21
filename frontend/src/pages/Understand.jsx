import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import VoicePlayer from "../components/VoicePlayer";
import { useAuth } from "../context/AuthContext";
import { api } from "../api/client";
import {
  isSpeechRecognitionSupported,
  startSpeechRecognition,
} from "../utils/speechUtils";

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
  { code: "Assamese", label: "Assamese (অसमীয়া)" },
  { code: "Urdu", label: "Urdu (اردو)" },
  { code: "English", label: "English" },
  { code: "Spanish", label: "Spanish (Español)" },
];

const SUGGESTION_PROMPTS = [
  {
    icon: "🤒",
    title: "Fever & Cough",
    text: "I have a fever of 100°F with cough and body ache since yesterday. What should I do?",
  },
  {
    icon: "💊",
    title: "Prescription Timetable",
    text: "Can you explain the daily schedule and food rules for all the medicines in my prescription?",
  },
  {
    icon: "🥛",
    title: "Medicine with Milk / Food",
    text: "Can I take my morning empty-stomach acidity tablet with milk or tea?",
  },
  {
    icon: "🫄",
    title: "Acidity & Gas Remedies",
    text: "What natural diet and home remedies help relieve severe gas and burning in chest?",
  },
  {
    icon: "🤕",
    title: "Dizziness & Head Spinning",
    text: "I am feeling dizzy when standing up quickly. Are there any safety precautions to take?",
  },
];

function formatUploadDate(iso) {
  if (!iso) return "";
  try {
    const d = new Date(iso);
    return d.toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export default function Understand() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const targetDocId = searchParams.get("docId");

  const [language, setLanguage] = useState(user?.language_preference || "Hindi");
  const [includePrescriptions, setIncludePrescriptions] = useState(true);
  const [userDocuments, setUserDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState(
    targetDocId ? [parseInt(targetDocId, 10)] : []
  );
  const [drawerOpen, setDrawerOpen] = useState(Boolean(targetDocId));

  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState("");

  // Audio Read-Along state per message: { [msgId]: { mode: "summary" | "full", activeIndex: number } }
  const [audioStateMap, setAudioStateMap] = useState({});

  // Voice recording state (Speech-to-Text)
  const [isRecording, setIsRecording] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState("");
  const recognitionControllerRef = useRef(null);
  const chatBottomRef = useRef(null);

  // Load user's uploaded medical records
  useEffect(() => {
    async function fetchDocs() {
      try {
        const docs = await api.getDocuments();
        if (Array.isArray(docs)) {
          const completed = docs.filter((d) => d.status === "COMPLETED");
          setUserDocuments(completed);
        }
      } catch (e) {
        console.warn("Could not load user documents for context:", e);
      }
    }
    fetchDocs();
  }, []);

  // Load chat history
  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    try {
      const history = await api.getHealthAssistantHistory();
      if (Array.isArray(history)) {
        setMessages(history);
      }
    } catch {
      // Ignore history error on fresh account
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  // Scroll to bottom on new messages
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // Toggle specific document selection
  const toggleDocSelection = (docId) => {
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) {
        return prev.filter((id) => id !== docId);
      } else {
        return [...prev, docId];
      }
    });
  };

  const selectAllDocs = () => {
    setSelectedDocIds(userDocuments.map((d) => d.id));
  };

  const clearDocSelection = () => {
    setSelectedDocIds([]);
  };

  // Helper to compile full step-by-step narration script
  const getFullGuidanceScript = (resp) => {
    if (!resp) return "";
    const parts = [];
    if (resp.direct_answer) parts.push(resp.direct_answer);
    if (resp.action_steps && resp.action_steps.length > 0) {
      parts.push("Recommended action steps:");
      parts.push(...resp.action_steps);
    }
    if (resp.home_care_and_diet && resp.home_care_and_diet.length > 0) {
      parts.push("Home care and diet advice:");
      parts.push(...resp.home_care_and_diet);
    }
    if (resp.when_to_see_doctor && resp.when_to_see_doctor.length > 0) {
      parts.push("When to see a doctor:");
      parts.push(...resp.when_to_see_doctor);
    }
    return parts.join("\n\n");
  };

  // Handle Send Query
  const handleSend = async (queryToSend) => {
    const text = (queryToSend || inputText).trim();
    if (!text || loading) return;

    setError("");
    setInputText("");
    setInterimTranscript("");

    // Optimistic user message preview
    const tempId = Date.now();
    const tempUserMsg = {
      id: tempId,
      sender: "user",
      query: text,
      response: null,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, tempUserMsg]);
    setLoading(true);

    try {
      const res = await api.askHealthAssistant({
        query: text,
        language,
        include_prescriptions: includePrescriptions,
        selected_document_ids: selectedDocIds,
      });

      setMessages((prev) =>
        prev.map((m) =>
          m.id === tempId
            ? {
                id: res.message_id || tempId,
                sender: "assistant",
                query: text,
                response: res.response,
                linked_documents: res.linked_documents || [],
                created_at: res.created_at || new Date().toISOString(),
              }
            : m
        )
      );
    } catch (err) {
      setError(err.message || "Failed to get advice from Health Assistant.");
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setInputText(text); // Keep text so user does not lose question
    } finally {
      setLoading(false);
    }
  };

  // Toggle Speech-to-Text Voice Microphone
  const toggleRecording = () => {
    if (isRecording) {
      recognitionControllerRef.current?.stop();
      setIsRecording(false);
      return;
    }

    if (!isSpeechRecognitionSupported()) {
      alert("Speech recognition is not supported in this browser. Please use Chrome, Edge, or Safari.");
      return;
    }

    setIsRecording(true);
    setInterimTranscript("");

    recognitionControllerRef.current = startSpeechRecognition({
      language,
      onInterim: (text) => {
        setInterimTranscript(text);
      },
      onResult: (finalText) => {
        setInputText((prev) => (prev ? `${prev} ${finalText}` : finalText));
        setInterimTranscript("");
        setIsRecording(false);
      },
      onError: (err) => {
        const errType = err?.error || err?.message || "";
        if (errType.includes("not-allowed") || errType.includes("permission")) {
          setError("Microphone permission was denied. Please allow microphone access in your browser settings to speak.");
        }
        setIsRecording(false);
        setInterimTranscript("");
      },
      onEnd: () => {
        setIsRecording(false);
      },
    });
  };

  // Clear Conversation History
  const handleClear = async () => {
    if (!confirm("Are you sure you want to clear this health conversation history?")) return;
    try {
      await api.clearHealthAssistantHistory();
      setMessages([]);
    } catch (err) {
      setError(err.message || "Failed to clear history.");
    }
  };

  return (
    <div className="doc-detail-page assistant-page">
      {/* Top Header & Settings Row */}
      <div className="assistant-header-row">
        <div>
          <div className="page-eyebrow">02 &middot; Interactive Regional Healthcare</div>
          <h1 style={{ margin: 0, fontSize: 32 }}>AI Health Assistant</h1>
          <p className="page-sub" style={{ margin: "6px 0 0" }}>
            Speak or type symptoms and prescription questions in your native language for instant clinical triage & voice guidance.
          </p>
        </div>

        <div className="assistant-controls-bar">
          <div className="lang-selector-group">
            <label htmlFor="assistant-lang-select">Language:</label>
            <select
              id="assistant-lang-select"
              className="lang-selector-select"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {REGIONAL_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>
          </div>

          <button
            className={`btn-prescription-toggle ${includePrescriptions ? "active" : ""}`}
            type="button"
            onClick={() => setIncludePrescriptions(!includePrescriptions)}
            title="When active, AI references your uploaded prescriptions"
          >
            <span>🩺 Link Prescriptions:</span>
            <strong>{includePrescriptions ? "ON" : "OFF"}</strong>
          </button>

          {userDocuments.length > 0 && includePrescriptions && (
            <button
              className={`btn-doc-drawer-toggle ${drawerOpen ? "is-open" : ""}`}
              type="button"
              onClick={() => setDrawerOpen(!drawerOpen)}
              title="View and select specific linked records"
            >
              <span>📑 Records ({selectedDocIds.length > 0 ? selectedDocIds.length : `${userDocuments.length} active`})</span>
              <span>{drawerOpen ? "▲" : "▼"}</span>
            </button>
          )}

          {messages.length > 0 && (
            <button
              className="btn-danger-outline"
              type="button"
              style={{ fontSize: "12.5px", padding: "6px 12px" }}
              onClick={handleClear}
            >
              🗑️ Clear Chat
            </button>
          )}
        </div>
      </div>

      {/* Linked Prescriptions Context Transparency Drawer */}
      {includePrescriptions && userDocuments.length > 0 && (
        <div className={`linked-prescriptions-drawer ${drawerOpen ? "is-expanded" : "is-collapsed"}`}>
          <div className="drawer-header-row">
            <div className="drawer-title">
              <span className="drawer-icon">🩺</span>
              <strong>Active Linked Prescriptions & Lab Records:</strong>
              <span className="drawer-subtitle">
                {selectedDocIds.length === 0
                  ? `(All ${userDocuments.length} recent records are currently linked)`
                  : `(Restricted to ${selectedDocIds.length} selected record${selectedDocIds.length > 1 ? "s" : ""})`}
              </span>
            </div>

            <div className="drawer-actions" style={{ display: "flex", gap: "10px" }}>
              {selectedDocIds.length > 0 ? (
                <>
                  <button className="btn-link-action" type="button" onClick={selectAllDocs}>
                    Select All ({userDocuments.length})
                  </button>
                  <button className="btn-link-action" type="button" onClick={clearDocSelection}>
                    Clear Filter
                  </button>
                </>
              ) : (
                <span className="text-muted-xs">Click any prescription below to isolate questions</span>
              )}
            </div>
          </div>

          <div className="linked-docs-chips-grid">
            {userDocuments.map((doc) => {
              const struct = doc.structured_data || {};
              const isSelected = selectedDocIds.includes(doc.id);
              const medCount = struct.medications?.length || 0;

              return (
                <button
                  key={doc.id}
                  type="button"
                  className={`linked-doc-chip ${isSelected ? "selected" : ""}`}
                  onClick={() => toggleDocSelection(doc.id)}
                  title={isSelected ? "Uncheck to remove from context" : "Click to focus on this prescription"}
                >
                  <span className="chip-check">{isSelected ? "☑" : "☐"}</span>
                  <div className="chip-meta">
                    <div className="chip-title-row">
                      <span className="chip-doc-name">{doc.document_name}</span>
                      {doc.uploaded_at && (
                        <span className="chip-doc-date">📅 {formatUploadDate(doc.uploaded_at)}</span>
                      )}
                    </div>
                    <span className="chip-doc-sub">
                      {struct.doctor_or_hospital || "Doctor Prescription"} &middot; {medCount} med{medCount === 1 ? "" : "s"}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {error && <div className="form-error" style={{ marginBottom: 16 }}>{error}</div>}

      {/* Main Chat Conversation Container */}
      <div className="assistant-chat-container">
        {loadingHistory ? (
          <div className="empty-state" style={{ padding: "60px 0" }}>
            Loading Health Assistant conversation&hellip;
          </div>
        ) : messages.length === 0 ? (
          /* Empty / Welcome State with Suggestion Prompts */
          <div className="assistant-welcome-card">
            <div className="brand-mark" style={{ width: 52, height: 52, fontSize: 24, margin: "0 auto 16px" }}>
              🌿
            </div>
            <h2>Namaste! How can I assist with your health today?</h2>
            <p className="page-sub" style={{ maxWidth: "60ch", margin: "10px auto 28px" }}>
              Ask about symptoms, food precautions, home remedies, or question details about your prescriptions.
              You can type below or tap the microphone to speak in <strong>{language}</strong>.
            </p>

            <div className="suggestion-chips-grid">
              {SUGGESTION_PROMPTS.map((prompt, idx) => (
                <button
                  key={idx}
                  className="suggestion-chip-card"
                  type="button"
                  onClick={() => handleSend(prompt.text)}
                >
                  <div className="chip-icon">{prompt.icon}</div>
                  <div className="chip-text-wrap">
                    <div className="chip-title">{prompt.title}</div>
                    <div className="chip-desc">{prompt.text}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          /* Message Stream */
          <div className="chat-messages-stream">
            {messages.map((msg, idx) => {
              const resp = msg.response;
              const urgency = resp?.urgency_level || "MILD";
              const msgId = msg.id || idx;
              const currentAudio = audioStateMap[msgId] || { mode: "summary", activeIndex: -1 };
              const isSummaryMode = currentAudio.mode === "summary";

              const fullGuidanceText = getFullGuidanceScript(resp);

              return (
                <div key={msgId} className="chat-message-group">
                  {/* User Question Bubble */}
                  <div className="user-query-bubble">
                    <div className="user-query-label">👤 Your Question:</div>
                    <div className="user-query-text">{msg.query}</div>
                  </div>

                  {/* AI Health Assistant Response Card */}
                  {resp ? (
                    <div className={`assistant-response-card urgency-${urgency.toLowerCase()}`}>
                      {/* Urgency Badge Header & Audio Controls */}
                      <div className="response-header">
                        <div className="response-badge-wrap">
                          <span className={`triage-badge badge-${urgency.toLowerCase()}`}>
                            {resp.urgency_badge || (urgency === "EMERGENCY" ? "🔴 Red Alert" : urgency === "MODERATE" ? "🟡 Clinic Visit" : "🟢 Mild Care")}
                          </span>
                          <span className="urgency-reason-text">
                            {resp.urgency_reason}
                          </span>
                        </div>

                        {/* Dual-Mode Audio Bar with Read-Along Support */}
                        <div className="response-audio-wrapper">
                          <div className="audio-mode-pills">
                            <button
                              type="button"
                              className={`audio-mode-btn ${isSummaryMode ? "active" : ""}`}
                              onClick={() =>
                                setAudioStateMap((prev) => ({
                                  ...prev,
                                  [msgId]: { ...prev[msgId], mode: "summary" },
                                }))
                              }
                              title="Listen to conversational spoken summary"
                            >
                              🎧 Summary
                            </button>
                            <button
                              type="button"
                              className={`audio-mode-btn ${!isSummaryMode ? "active" : ""}`}
                              onClick={() =>
                                setAudioStateMap((prev) => ({
                                  ...prev,
                                  [msgId]: { ...prev[msgId], mode: "full" },
                                }))
                              }
                              title="Read full guidance checklist step-by-step with glowing highlights"
                            >
                              📖 Read Full Guidance
                            </button>
                          </div>

                          <VoicePlayer
                            text={isSummaryMode ? (resp.spoken_narration || resp.direct_answer) : fullGuidanceText}
                            language={language}
                            label={isSummaryMode ? "🔊 Listen to Summary" : "🔊 Read Guidance Aloud"}
                            onChunkChange={(chunkIdx) => {
                              setAudioStateMap((prev) => ({
                                ...prev,
                                [msgId]: { ...prev[msgId], activeIndex: chunkIdx },
                              }));
                            }}
                          />
                        </div>
                      </div>

                      {/* Direct Plain-Language Clinical Answer */}
                      <div
                        className={`response-direct-answer ${
                          !isSummaryMode && currentAudio.activeIndex === 0 ? "speech-highlight-glow" : ""
                        }`}
                      >
                        {resp.direct_answer}
                      </div>

                      {/* Action Steps Checklist */}
                      {resp.action_steps && resp.action_steps.length > 0 && (
                        <div className="response-section-box">
                          <h4>📋 Recommended Action Steps:</h4>
                          <ul className="action-steps-list">
                            {resp.action_steps.map((step, sIdx) => {
                              // Estimate chunk index offset for full guidance read-along
                              const isStepActive = !isSummaryMode && currentAudio.activeIndex === (sIdx + 1);
                              return (
                                <li
                                  key={sIdx}
                                  className={isStepActive ? "speech-highlight-step" : ""}
                                >
                                  {step}
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      )}

                      {/* Home Care & Diet Recommendations */}
                      {resp.home_care_and_diet && resp.home_care_and_diet.length > 0 && (
                        <div className="response-section-box diet-box">
                          <h4>🌿 Home Care, Diet & Hydration:</h4>
                          <ul>
                            {resp.home_care_and_diet.map((tip, tIdx) => (
                              <li key={tIdx}>{tip}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Warning & When to See Doctor Callout */}
                      {resp.when_to_see_doctor && resp.when_to_see_doctor.length > 0 && (
                        <div className="response-warning-box">
                          <h4>⚠️ When to Consult a Doctor Immediately:</h4>
                          <ul>
                            {resp.when_to_see_doctor.map((warn, wIdx) => (
                              <li key={wIdx}>{warn}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Emergency 108 Callout for Red Alerts */}
                      {urgency === "EMERGENCY" && (
                        <div className="emergency-callout-banner">
                          <span style={{ fontSize: 24 }}>🚨</span>
                          <div>
                            <strong>Emergency Assistance:</strong>
                            <p style={{ margin: "2px 0 0" }}>
                              If symptoms are severe, dial <strong>108 (National Ambulance Service)</strong> or visit the nearest emergency hospital immediately.
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    /* Loading response state */
                    <div className="assistant-response-card loading-card">
                      <div className="typing-indicator">
                        <span className="dot" />
                        <span className="dot" />
                        <span className="dot" />
                        <span style={{ marginLeft: 8, fontStyle: "italic", color: "var(--ink-soft)" }}>
                          Consulting clinical knowledge & analyzing symptoms in {language}&hellip;
                        </span>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
            <div ref={chatBottomRef} />
          </div>
        )}
      </div>

      {/* Live Interim Transcript Feedback Banner */}
      {(isRecording || interimTranscript) && (
        <div className="live-mic-banner">
          <span className="mic-pulsing-dot" />
          <span>
            {interimTranscript ? `"${interimTranscript}"` : `Listening in ${language}… Please speak clearly into your microphone.`}
          </span>
        </div>
      )}

      {/* Bottom Input Action Bar (Voice Mic + Text + Send) */}
      <form
        className="assistant-input-bar"
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
      >
        <button
          className={`btn-mic-record ${isRecording ? "is-recording" : ""}`}
          type="button"
          onClick={toggleRecording}
          title={isRecording ? "Stop recording speech" : `Speak in ${language}`}
        >
          <span className="mic-icon">{isRecording ? "⏹️" : "🎤"}</span>
          <span className="mic-text">
            {isRecording ? "Stop" : `Speak (${language})`}
          </span>
        </button>

        <input
          className="assistant-text-input"
          type="text"
          placeholder={`Ask health questions or describe symptoms in ${language}\u2026`}
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          disabled={loading}
        />

        <button
          className="btn-ai-explain btn-send"
          type="submit"
          disabled={!inputText.trim() || loading}
        >
          <span>{loading ? "Thinking\u2026" : "➤ Send"}</span>
        </button>
      </form>
    </div>
  );
}
