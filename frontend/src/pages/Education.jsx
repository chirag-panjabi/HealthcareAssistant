import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { speakText, stopSpeaking, isSpeaking } from "../utils/speechUtils";

const UIP_CATEGORY_TABS = [
  { id: "child_health", label: "👶 Child Health & Vaccines", badge: "UIP India" },
  { id: "maternal_care", label: "🤰 Maternal & Pregnancy Care", badge: "MoHFW" },
  { id: "ors_diarrhea", label: "💧 ORS & Diarrhea Lifesaver", badge: "WHO Protocol" },
  { id: "seasonal_prevention", label: "🦟 Seasonal Protection", badge: "Hygiene" },
  { id: "chronic_lifestyle", label: "🩺 BP & Diabetes Care", badge: "Lifestyle" },
];

export function Education() {
  const { user } = useAuth();

  const [activeTab, setActiveTab] = useState("child_health");
  const [guides, setGuides] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Child Immunization State
  const [dob, setDob] = useState(() => {
    // Default to a 6-month-old infant for immediate interactive demo
    const d = new Date();
    d.setMonth(d.getMonth() - 6);
    return d.toISOString().split("T")[0];
  });
  const [childrenList, setChildrenList] = useState([]);
  const [selectedChildId, setSelectedChildId] = useState("");
  const [immunizationData, setImmunizationData] = useState(null);
  const [immunizationLoading, setImmunizationLoading] = useState(false);

  // Child Creation Modal
  const [showAddChildModal, setShowAddChildModal] = useState(false);
  const [childForm, setChildForm] = useState({
    name: "",
    date_of_birth: "",
    gender: "M",
    birth_weight_kg: "",
    blood_group: "",
  });
  const [childSubmitting, setChildSubmitting] = useState(false);

  // Voice narration state
  const [speakingSection, setSpeakingSection] = useState(null);

  // Load Guides and Children Profiles
  const loadInitialData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [guidesRes, childrenRes] = await Promise.allSettled([
        api.getEducationGuides(),
        user ? api.getChildrenProfiles() : Promise.resolve([]),
      ]);

      if (guidesRes.status === "fulfilled") {
        setGuides(guidesRes.value.guides || []);
      }

      if (childrenRes.status === "fulfilled" && Array.isArray(childrenRes.value)) {
        setChildrenList(childrenRes.value);
        if (childrenRes.value.length > 0) {
          setSelectedChildId(String(childrenRes.value[0].id));
          setDob(childrenRes.value[0].date_of_birth);
        }
      }
    } catch (err) {
      console.error("Failed to load education data:", err);
      setError("Failed to load health education resources. Please refresh.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // Fetch Immunization Schedule
  const loadSchedule = useCallback(async () => {
    try {
      setImmunizationLoading(true);
      const params = {};
      if (selectedChildId) {
        params.child_id = selectedChildId;
      } else if (dob) {
        params.dob = dob;
      }

      const res = await api.getImmunizationSchedule(params);
      setImmunizationData(res);
    } catch (err) {
      console.error("Failed to load immunization schedule:", err);
    } finally {
      setImmunizationLoading(false);
    }
  }, [selectedChildId, dob]);

  useEffect(() => {
    loadSchedule();
  }, [loadSchedule]);

  // Handle Child Profile Selection
  const handleChildSelect = (e) => {
    const val = e.target.value;
    setSelectedChildId(val);
    if (val) {
      const found = childrenList.find((c) => String(c.id) === val);
      if (found) {
        setDob(found.date_of_birth);
      }
    }
  };

  // Toggle Vaccine Dose Status
  const handleToggleDose = async (vaccineCode, currentStatus) => {
    if (!selectedChildId) {
      alert("Please save or select a Child Profile to record administered vaccine doses.");
      return;
    }

    const newStatus = currentStatus === "COMPLETED" ? "PENDING" : "COMPLETED";
    try {
      await api.toggleVaccineDose(selectedChildId, vaccineCode, {
        status: newStatus,
        administered_at: "Local PHC / Hospital",
        notes: "Logged via Healthcare Assistant",
      });
      // Refresh schedule and children list
      await loadSchedule();
      if (user) {
        const updatedChildren = await api.getChildrenProfiles();
        setChildrenList(updatedChildren);
      }
    } catch (err) {
      alert("Failed to update vaccine record: " + (err.message || "Unknown error"));
    }
  };

  // Handle Add Child Form Submit
  const handleCreateChild = async (e) => {
    e.preventDefault();
    if (!childForm.name.trim() || !childForm.date_of_birth) {
      alert("Please enter child's name and date of birth.");
      return;
    }

    try {
      setChildSubmitting(true);
      const payload = {
        name: childForm.name.trim(),
        date_of_birth: childForm.date_of_birth,
        gender: childForm.gender,
        birth_weight_kg: childForm.birth_weight_kg ? parseFloat(childForm.birth_weight_kg) : null,
        blood_group: childForm.blood_group.trim() || null,
      };
      const created = await api.createChildProfile(payload);
      setChildrenList((prev) => [...prev, created]);
      setSelectedChildId(String(created.id));
      setDob(created.date_of_birth);
      setShowAddChildModal(false);
      setChildForm({
        name: "",
        date_of_birth: "",
        gender: "M",
        birth_weight_kg: "",
        blood_group: "",
      });
    } catch (err) {
      alert("Failed to save child profile: " + (err.message || "Unknown error"));
    } finally {
      setChildSubmitting(false);
    }
  };

  // Audio speech narration
  const handleListenGuide = (guide) => {
    if (speakingSection === guide.id && isSpeaking()) {
      stopSpeaking();
      setSpeakingSection(null);
      return;
    }

    stopSpeaking();
    setSpeakingSection(guide.id);
    const script = guide.audio_script || `${guide.title}. ${guide.summary}`;
    const lang = user?.preferred_language || "Hindi";
    speakText(script, lang, {
      rate: 0.88,
      onEnd: () => setSpeakingSection(null),
      onError: () => setSpeakingSection(null),
    });
  };

  const activeGuide = guides.find((g) => g.id === activeTab);

  return (
    <div className="education-page-container">
      {/* Top Hero Banner */}
      <section className="education-hero-banner">
        <div className="hero-text-content">
          <div className="hero-badge-row">
            <span className="badge-rural-care">🛡️ MOHFW & WHO CLINICAL STANDARDS</span>
            <span className="badge-free-care">PUBLIC HEALTH EDUCATION</span>
          </div>
          <h1>Preventive Health & Maternal / Child Care</h1>
          <p>
            Evidence-based healthcare guidelines for rural Indian families: Indian Universal
            Immunization Programme (UIP) schedule calculator, safe pregnancy milestones, ORS
            diarrhea protocol, and voice guidance in regional languages.
          </p>
        </div>
        <div className="hero-side-quicklink">
          <div className="immunization-quickcard">
            <div className="quickcard-icon">👶</div>
            <div className="quickcard-text">
              <strong>Vaccine Due Tracker</strong>
              <small>Never miss a child's milestone</small>
            </div>
            <button
              type="button"
              className="btn-quickcard-action"
              onClick={() => setActiveTab("child_health")}
            >
              Check Vaccines →
            </button>
          </div>
        </div>
      </section>

      {/* Category Navigation Bar */}
      <nav className="education-tabs-nav" aria-label="Education Categories">
        {UIP_CATEGORY_TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            className={`edu-tab-btn ${activeTab === tab.id ? "active" : ""}`}
            onClick={() => {
              stopSpeaking();
              setSpeakingSection(null);
              setActiveTab(tab.id);
            }}
          >
            <span className="edu-tab-label">{tab.label}</span>
            <span className="edu-tab-tag">{tab.badge}</span>
          </button>
        ))}
      </nav>

      {loading && (
        <div className="loading-state">
          <div className="spinner" />
          <p>Loading health education resources...</p>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      {/* ========================================================================= */}
      {/* TAB 1: CHILD HEALTH & IMMUNIZATION CALCULATOR */}
      {/* ========================================================================= */}
      {activeTab === "child_health" && (
        <div className="child-health-section">
          {/* Controls Card */}
          <div className="child-calc-controls-card">
            <div className="controls-header">
              <div className="controls-title">
                <h2>🗓️ Universal Immunization Programme (UIP) Calculator</h2>
                <p>
                  Enter child's date of birth to calculate exact scheduled dates for all government-recommended
                  vaccines from birth to 16 years.
                </p>
              </div>
              {user && (
                <button
                  type="button"
                  className="btn-add-child"
                  onClick={() => setShowAddChildModal(true)}
                >
                  ➕ Add Child Profile
                </button>
              )}
            </div>

            <div className="controls-inputs-row">
              {childrenList.length > 0 && (
                <div className="control-input-group">
                  <label htmlFor="childSelect">Saved Child Profile:</label>
                  <select
                    id="childSelect"
                    value={selectedChildId}
                    onChange={handleChildSelect}
                    className="edu-select-input"
                  >
                    <option value="">-- Custom Date of Birth --</option>
                    {childrenList.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.gender === "M" ? "Boy" : "Girl"}, b. {c.date_of_birth}) -{" "}
                        {c.completed_doses_count || 0} Doses Given
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="control-input-group">
                <label htmlFor="dobInput">Date of Birth (DOB):</label>
                <input
                  type="date"
                  id="dobInput"
                  value={dob}
                  onChange={(e) => {
                    setSelectedChildId("");
                    setDob(e.target.value);
                  }}
                  max={new Date().toISOString().split("T")[0]}
                  className="edu-date-input"
                />
              </div>

              {immunizationData?.current_age && (
                <div className="age-display-badge">
                  <span className="age-label">Current Age:</span>
                  <span className="age-value">👶 {immunizationData.current_age}</span>
                </div>
              )}
            </div>
          </div>

          {/* Metric Summary Scorecard */}
          {immunizationData?.summary && (
            <div className="immunization-summary-grid">
              <div className="summary-card total">
                <div className="card-number">{immunizationData.summary.total_vaccines}</div>
                <div className="card-label">Total Vaccines</div>
              </div>
              <div className="summary-card completed">
                <div className="card-number">✅ {immunizationData.summary.completed}</div>
                <div className="card-label">Administered</div>
              </div>
              <div className="summary-card due">
                <div className="card-number">⚡ {immunizationData.summary.due_now}</div>
                <div className="card-label">Due Now (This Month)</div>
              </div>
              <div className="summary-card overdue">
                <div className="card-number">⚠️ {immunizationData.summary.overdue}</div>
                <div className="card-label">Past Due / Catch-up</div>
              </div>
              <div className="summary-card upcoming">
                <div className="card-number">📅 {immunizationData.summary.upcoming}</div>
                <div className="card-label">Future Scheduled</div>
              </div>
            </div>
          )}

          {/* Schedule Milestone Timeline */}
          {immunizationLoading ? (
            <div className="loading-state">
              <div className="spinner" />
              <p>Calculating vaccination milestones...</p>
            </div>
          ) : immunizationData?.schedule ? (
            <div className="milestones-timeline-container">
              {immunizationData.schedule.map((milestone, idx) => (
                <div key={idx} className="milestone-block">
                  <div className="milestone-header">
                    <div className="milestone-title-row">
                      <span className="milestone-badge">AGE: {milestone.milestone}</span>
                      <span className="milestone-date">📅 Target Date: {milestone.target_date}</span>
                    </div>
                  </div>

                  <div className="milestone-vaccines-grid">
                    {milestone.vaccines.map((vac) => {
                      const isGiven = vac.status === "COMPLETED";
                      const isOverdue = vac.status === "OVERDUE";
                      const isDueNow = vac.status === "DUE_NOW";

                      return (
                        <div
                          key={vac.code}
                          className={`vaccine-card ${isGiven ? "given" : isOverdue ? "overdue" : isDueNow ? "due-now" : "upcoming"}`}
                        >
                          <div className="vaccine-card-top">
                            <div className="vaccine-title">
                              <strong>{vac.name}</strong>
                              <span className="vaccine-code">{vac.code}</span>
                            </div>
                            <span
                              className={`status-pill ${
                                isGiven
                                  ? "pill-completed"
                                  : isOverdue
                                  ? "pill-overdue"
                                  : isDueNow
                                  ? "pill-due"
                                  : "pill-upcoming"
                              }`}
                            >
                              {isGiven
                                ? "✅ Completed"
                                : isOverdue
                                ? "⚠️ Overdue"
                                : isDueNow
                                ? "⚡ Due Now"
                                : "📅 Upcoming"}
                            </span>
                          </div>

                          <div className="vaccine-details">
                            <div className="detail-item">
                              <span className="detail-label">Protects Against:</span>
                              <span className="detail-value">{vac.protects_against}</span>
                            </div>
                            <div className="detail-item">
                              <span className="detail-label">Route & Dose:</span>
                              <span className="detail-value">
                                {vac.route} • {vac.dose}
                              </span>
                            </div>
                          </div>

                          {user && selectedChildId && (
                            <div className="vaccine-card-actions">
                              <button
                                type="button"
                                className={`btn-toggle-dose ${isGiven ? "is-given" : ""}`}
                                onClick={() => handleToggleDose(vac.code, vac.status)}
                              >
                                {isGiven ? "✓ Marked Administered" : "Mark as Given"}
                              </button>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      )}

      {/* ========================================================================= */}
      {/* TABS 2–5: CLINICAL PREVENTIVE GUIDES (MATERNAL, ORS, SEASONAL, CHRONIC) */}
      {/* ========================================================================= */}
      {activeTab !== "child_health" && activeGuide && (
        <div className="guide-content-section">
          {/* Guide Header Banner */}
          <div className="guide-banner-card">
            <div className="guide-banner-top">
              <span className="guide-icon">{activeGuide.icon}</span>
              <div className="guide-titles">
                <h2>{activeGuide.title}</h2>
                <div className="hindi-title">{activeGuide.hindi_title}</div>
                <p>{activeGuide.summary}</p>
              </div>
            </div>

            <div className="guide-actions-bar">
              <button
                type="button"
                className={`btn-listen-guide ${speakingSection === activeGuide.id ? "speaking" : ""}`}
                onClick={() => handleListenGuide(activeGuide)}
              >
                {speakingSection === activeGuide.id && isSpeaking()
                  ? "⏹️ Stop Audio"
                  : `🔊 Listen (${user?.preferred_language === "mr" ? "Marathi" : user?.preferred_language === "gu" ? "Gujarati" : "Hindi"})`}
              </button>
              <span className="guide-badge-tag">{activeGuide.badge}</span>
            </div>
          </div>

          {/* High-Risk Danger Signs Callout Box */}
          {activeGuide.danger_signs && activeGuide.danger_signs.length > 0 && (
            <div className="danger-signs-alert-card">
              <div className="alert-header">
                <span className="alert-icon">🚨</span>
                <div>
                  <h3>Critical Danger Signs (खतरे के लक्षण - Immediate Hospital Transport)</h3>
                  <p>
                    If any of these warning signs appear, do not wait. Call <strong>108 Ambulance</strong> or
                    rush to the nearest Civil Hospital / Community Health Centre immediately.
                  </p>
                </div>
              </div>
              <ul className="danger-signs-list">
                {activeGuide.danger_signs.map((sign, idx) => (
                  <li key={idx} className="danger-sign-item">
                    <span className="bullet-cross">✖</span>
                    <span>{sign}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Guide Informational Sections */}
          <div className="guide-sections-grid">
            {activeGuide.sections.map((section, sIdx) => (
              <div key={sIdx} className="edu-section-card">
                <div className="section-card-header">
                  <span className="section-step-num">{sIdx + 1}</span>
                  <h3>{section.heading}</h3>
                </div>
                <ul className="section-points-list">
                  {section.points.map((pt, pIdx) => (
                    <li key={pIdx}>
                      <span className="bullet-check">✓</span>
                      <span>{pt}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* MODAL: ADD CHILD PROFILE */}
      {/* ========================================================================= */}
      {showAddChildModal && (
        <div className="modal-backdrop" onClick={() => setShowAddChildModal(false)}>
          <div
            className="modal-card"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-labelledby="modalTitle"
          >
            <div className="modal-header">
              <h2 id="modalTitle">👶 Add Child Profile</h2>
              <button
                type="button"
                className="btn-modal-close"
                onClick={() => setShowAddChildModal(false)}
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateChild} className="modal-form">
              <div className="form-group">
                <label htmlFor="cName">Child's Name / ID *</label>
                <input
                  type="text"
                  id="cName"
                  required
                  placeholder="e.g. Aarav, Baby of Sunita"
                  value={childForm.name}
                  onChange={(e) => setChildForm({ ...childForm, name: e.target.value })}
                />
              </div>

              <div className="form-row-2">
                <div className="form-group">
                  <label htmlFor="cDob">Date of Birth *</label>
                  <input
                    type="date"
                    id="cDob"
                    required
                    max={new Date().toISOString().split("T")[0]}
                    value={childForm.date_of_birth}
                    onChange={(e) => setChildForm({ ...childForm, date_of_birth: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="cGender">Gender *</label>
                  <select
                    id="cGender"
                    value={childForm.gender}
                    onChange={(e) => setChildForm({ ...childForm, gender: e.target.value })}
                  >
                    <option value="M">Boy (लड़का)</option>
                    <option value="F">Girl (लड़की)</option>
                    <option value="OTHER">Other</option>
                  </select>
                </div>
              </div>

              <div className="form-row-2">
                <div className="form-group">
                  <label htmlFor="cWeight">Birth Weight (kg)</label>
                  <input
                    type="number"
                    step="0.05"
                    id="cWeight"
                    placeholder="e.g. 2.8"
                    value={childForm.birth_weight_kg}
                    onChange={(e) => setChildForm({ ...childForm, birth_weight_kg: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="cBlood">Blood Group</label>
                  <select
                    id="cBlood"
                    value={childForm.blood_group}
                    onChange={(e) => setChildForm({ ...childForm, blood_group: e.target.value })}
                  >
                    <option value="">Unknown / Not Tested</option>
                    <option value="A+">A+</option>
                    <option value="A-">A-</option>
                    <option value="B+">B+</option>
                    <option value="B-">B-</option>
                    <option value="O+">O+</option>
                    <option value="O-">O-</option>
                    <option value="AB+">AB+</option>
                    <option value="AB-">AB-</option>
                  </select>
                </div>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="btn-cancel"
                  onClick={() => setShowAddChildModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary" disabled={childSubmitting}>
                  {childSubmitting ? "Saving..." : "Save Child Profile"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
export default Education;
