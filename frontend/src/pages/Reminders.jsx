import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";

export default function Reminders() {
  const [loading, setLoading] = useState(true);
  const [timeline, setTimeline] = useState(null);
  const [schedules, setSchedules] = useState([]);
  const [userDocs, setUserDocs] = useState([]);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Notification state
  const [notificationStatus, setNotificationStatus] = useState(
    typeof window !== "undefined" && "Notification" in window
      ? Notification.permission
      : "unsupported"
  );

  // Sync / Add modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [syncDocId, setSyncDocId] = useState("");
  const [isSyncing, setIsSyncing] = useState(false);

  // New Custom Medicine Form State
  const [customMed, setCustomMed] = useState({
    medicine_name: "",
    dosage: "1 tablet",
    meal_instruction: "after_food",
    duration: "5 days",
    timing_morning: true,
    timing_afternoon: false,
    timing_night: true,
    purpose_or_notes: "",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [todayData, allSchedules, docs] = await Promise.all([
        api.getTodayMedications(),
        api.getMedicationSchedules(),
        api.listDocuments(),
      ]);
      setTimeline(todayData);
      setSchedules(Array.isArray(allSchedules) ? allSchedules : []);
      if (Array.isArray(docs)) {
        setUserDocs(docs.filter((d) => d.status === "COMPLETED"));
      }
    } catch (err) {
      setError(err.message || "Failed to load medication reminders.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Request browser push notification permission
  const requestNotificationPermission = async () => {
    if (!("Notification" in window)) {
      alert("This browser does not support desktop notifications.");
      return;
    }
    try {
      const perm = await Notification.requestPermission();
      setNotificationStatus(perm);
      if (perm === "granted") {
        new Notification("Medication Reminders Enabled 🩺", {
          body: "You will receive reminders when it is time to take your medicines!",
          icon: "/favicon.ico",
        });
        setSuccessMsg("Browser notifications enabled!");
      }
    } catch (e) {
      console.error(e);
    }
  };

  // Mark dose as Taken / Skipped / Pending
  const handleLogDose = async (scheduleId, slot, status) => {
    try {
      await api.logDoseStatus({
        schedule_id: scheduleId,
        slot,
        status,
      });
      // Refresh today's timeline without full reload
      const updated = await api.getTodayMedications();
      setTimeline(updated);
      if (status === "TAKEN") {
        setSuccessMsg("Dose recorded! Keep up the healthy routine. 🌟");
      }
    } catch (err) {
      setError(err.message || "Could not update dose status.");
    }
  };

  // Sync all medicines from a selected prescription
  const handleSyncDocument = async (docId) => {
    if (!docId) return;
    setIsSyncing(true);
    setError("");
    setSuccessMsg("");
    try {
      const res = await api.syncMedicationsFromDocument(docId);
      setSuccessMsg(res.message || "Prescription synced successfully!");
      setSyncDocId("");
      await loadData();
    } catch (err) {
      setError(err.message || "Failed to sync prescription medications.");
    } finally {
      setIsSyncing(false);
    }
  };

  // Delete / Archive a schedule
  const handleDeleteSchedule = async (id, name) => {
    if (!window.confirm(`Are you sure you want to remove reminder for "${name}"?`)) return;
    try {
      await api.deleteMedicationSchedule(id);
      setSuccessMsg(`Reminder for ${name} removed.`);
      await loadData();
    } catch (err) {
      setError(err.message || "Could not delete reminder.");
    }
  };

  // Create custom medication schedule
  const handleCreateCustomMed = async (e) => {
    e.preventDefault();
    if (!customMed.medicine_name.trim()) return;

    try {
      await api.createMedicationSchedule(customMed);
      setSuccessMsg(`Added ${customMed.medicine_name} to your daily schedule!`);
      setShowAddModal(false);
      setCustomMed({
        medicine_name: "",
        dosage: "1 tablet",
        meal_instruction: "after_food",
        duration: "5 days",
        timing_morning: true,
        timing_afternoon: false,
        timing_night: true,
        purpose_or_notes: "",
      });
      await loadData();
    } catch (err) {
      setError(err.message || "Failed to add medication schedule.");
    }
  };

  const summary = timeline?.summary || {
    total_doses: 0,
    taken_doses: 0,
    skipped_doses: 0,
    pending_doses: 0,
    adherence_rate: 100,
    streak_days: 0,
    next_dose: null,
  };

  return (
    <div className="reminders-page">
      {/* Top Header */}
      <div className="page-head">
        <div>
          <div className="page-eyebrow">03 &middot; DAILY MEDICATION ADHERENCE & TIMELINE</div>
          <h1 className="page-title">Medication Reminders</h1>
          <p className="page-sub">
            Track daily medicine schedules, food rules, and sync directly from your prescriptions.
          </p>
        </div>

        <div className="page-actions-row">
          {notificationStatus !== "granted" && notificationStatus !== "unsupported" && (
            <button
              className="btn btn-outline"
              type="button"
              onClick={requestNotificationPermission}
            >
              🔔 Enable Notifications
            </button>
          )}
          <button
            className="btn btn-primary"
            type="button"
            onClick={() => setShowAddModal(true)}
          >
            + Add Custom Medicine
          </button>
        </div>
      </div>

      {error && <div className="form-error" style={{ marginBottom: 16 }}>{error}</div>}
      {successMsg && (
        <div className="form-success" style={{ marginBottom: 16 }}>
          {successMsg}
          <button
            type="button"
            className="toast-close"
            onClick={() => setSuccessMsg("")}
          >
            ✕
          </button>
        </div>
      )}

      {/* Prescription Quick Sync Bar */}
      {userDocs.length > 0 && (
        <div className="sync-prescriptions-banner">
          <div className="sync-banner-text">
            <span className="sync-icon">⚡</span>
            <div>
              <strong>Quick Sync from Prescription</strong>
              <div className="sync-sub">Auto-extract schedules, meal instructions & duration in 1-click.</div>
            </div>
          </div>

          <div className="sync-banner-controls">
            <select
              className="input-select"
              value={syncDocId}
              onChange={(e) => setSyncDocId(e.target.value)}
              disabled={isSyncing}
              aria-label="Select prescription to sync"
            >
              <option value="">Select a prescription to sync...</option>
              {userDocs.map((doc) => {
                const medCount = doc.structured_data?.medications?.length || 0;
                return (
                  <option key={doc.id} value={doc.id}>
                    {doc.document_name} ({medCount} med{medCount === 1 ? "" : "s"})
                  </option>
                );
              })}
            </select>

            <button
              className="btn btn-primary btn-sm"
              type="button"
              disabled={!syncDocId || isSyncing}
              onClick={() => handleSyncDocument(syncDocId)}
            >
              {isSyncing ? "Syncing..." : "⚡ Sync Medicines"}
            </button>
          </div>
        </div>
      )}

      {/* Adherence Scorecard & Next Dose Banner */}
      <div className="reminders-summary-grid">
        {/* Next Dose Banner */}
        <div className="next-dose-card">
          <div className="card-badge">NEXT UPCOMING DOSE</div>
          {summary.next_dose ? (
            <div>
              <div className="next-dose-slot">
                {summary.next_dose.slot_label === "Morning" && "☀️ Morning Dose"}
                {summary.next_dose.slot_label === "Afternoon" && "🌤️ Afternoon Dose"}
                {summary.next_dose.slot_label === "Night" && "🌙 Night Dose"}
                <span className="next-dose-time">⏰ {summary.next_dose.time}</span>
              </div>
              <div className="next-dose-meds">
                {summary.next_dose.medicines.map((name, i) => (
                  <span key={i} className="next-med-pill">{name}</span>
                ))}
              </div>
            </div>
          ) : (
            <div className="all-caught-up">
              <span className="caught-up-icon">✨</span>
              <div>
                <strong>All caught up for today!</strong>
                <div className="text-muted-xs">No pending medications remaining.</div>
              </div>
            </div>
          )}
        </div>

        {/* Adherence & Streak Card */}
        <div className="adherence-card">
          <div className="adherence-header">
            <div>
              <div className="card-badge">TODAY'S ADHERENCE</div>
              <div className="adherence-rate-num">{summary.adherence_rate}%</div>
            </div>
            <div className="streak-badge">
              <span className="streak-flame">🔥</span>
              <div>
                <strong className="streak-count">{summary.streak_days} Day{summary.streak_days === 1 ? "" : "s"}</strong>
                <div className="streak-label">Streak</div>
              </div>
            </div>
          </div>

          <div className="adherence-bar-track">
            <div
              className="adherence-bar-fill"
              style={{ width: `${summary.adherence_rate}%` }}
            />
          </div>

          <div className="adherence-stats-row">
            <span>✅ {summary.taken_doses} Taken</span>
            <span>⏳ {summary.pending_doses} Pending</span>
            <span>❌ {summary.skipped_doses} Skipped</span>
          </div>
        </div>
      </div>

      {/* Interactive Daily Timeline Slots */}
      {loading ? (
        <div className="empty-state" style={{ padding: "60px 0" }}>
          <div className="spinner" />
          <p>Loading your daily medication schedule...</p>
        </div>
      ) : summary.total_doses === 0 ? (
        <div className="empty-state reminders-empty-card">
          <div className="empty-icon">💊</div>
          <h3>No Active Medication Schedules</h3>
          <p>
            You have not added any medicines to your daily reminder list yet.
          </p>
          <div className="empty-state-actions">
            <Link to="/documents" className="btn btn-outline">
              📋 View Prescriptions
            </Link>
            <button
              className="btn btn-primary"
              type="button"
              onClick={() => setShowAddModal(true)}
            >
              + Add Medicine Manually
            </button>
          </div>
        </div>
      ) : (
        <div className="timeline-slots-container">
          {["morning", "afternoon", "night"].map((slotKey) => {
            const slot = timeline?.slots?.[slotKey];
            if (!slot || slot.items.length === 0) return null;

            return (
              <div key={slotKey} className="timeline-slot-section">
                <div className="slot-section-header">
                  <div className="slot-title">
                    <span className="slot-icon">{slot.icon}</span>
                    <div>
                      <strong>{slot.label}</strong>
                      <span className="slot-time-badge">⏰ {slot.time}</span>
                    </div>
                  </div>
                  <div className="slot-count-badge">
                    {slot.items.filter((i) => i.status === "TAKEN").length}/{slot.items.length} Taken
                  </div>
                </div>

                <div className="slot-items-grid">
                  {slot.items.map((item) => {
                    const isTaken = item.status === "TAKEN";
                    const isSkipped = item.status === "SKIPPED";

                    return (
                      <div
                        key={`${item.schedule_id}-${slotKey}`}
                        className={`dose-card ${item.status.toLowerCase()}`}
                      >
                        <div className="dose-card-top">
                          <div>
                            <h4 className="dose-med-name">{item.medicine_name}</h4>
                            <div className="dose-meta-row">
                              <span className="dose-tag dosage">{item.dosage}</span>
                              <span className={`dose-tag meal ${item.meal_instruction}`}>
                                {item.meal_instruction === "before_food" && "⚠️ Empty Stomach / Before Food"}
                                {item.meal_instruction === "after_food" && "🍽️ After Food"}
                                {item.meal_instruction === "with_food" && "🥣 With Food"}
                                {item.meal_instruction === "anytime" && "🕒 Anytime"}
                              </span>
                              {item.duration && (
                                <span className="dose-tag duration">⏳ {item.duration}</span>
                              )}
                            </div>
                          </div>

                          <div className="dose-status-indicator">
                            {isTaken && <span className="status-pill taken">✅ Taken</span>}
                            {isSkipped && <span className="status-pill skipped">❌ Skipped</span>}
                            {!isTaken && !isSkipped && (
                              <span className="status-pill pending">⏰ Pending</span>
                            )}
                          </div>
                        </div>

                        {item.notes && (
                          <div className="dose-notes-snippet">
                            💡 <em>{item.notes}</em>
                          </div>
                        )}

                        {item.document_name && (
                          <div className="dose-doc-source">
                            Prescribed in: <strong>{item.document_name}</strong>
                          </div>
                        )}

                        <div className="dose-card-actions">
                          {!isTaken && !isSkipped ? (
                            <>
                              <button
                                className="btn btn-primary btn-sm btn-mark-taken"
                                type="button"
                                onClick={() => handleLogDose(item.schedule_id, slotKey, "TAKEN")}
                              >
                                ✅ Mark as Taken
                              </button>
                              <button
                                className="btn btn-outline btn-sm"
                                type="button"
                                onClick={() => handleLogDose(item.schedule_id, slotKey, "SKIPPED")}
                              >
                                Skip
                              </button>
                            </>
                          ) : (
                            <button
                              className="btn-link-action"
                              type="button"
                              onClick={() => handleLogDose(item.schedule_id, slotKey, "PENDING")}
                            >
                              ↩ Undo & Mark Pending
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Active Schedules Management Table */}
      {schedules.length > 0 && (
        <div className="active-schedules-card">
          <div className="schedules-card-header">
            <div className="schedules-title-group">
              <span className="schedules-header-icon">📑</span>
              <div>
                <div className="schedules-title-row">
                  <h3>All Active Medicine Schedules</h3>
                  <span className="schedules-count-badge">
                    {schedules.length} Schedule{schedules.length === 1 ? "" : "s"}
                  </span>
                </div>
                <p className="schedules-sub">
                  Overview of all ongoing prescriptions, dosages, timing slots, and duration.
                </p>
              </div>
            </div>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => setShowAddModal(true)}
            >
              + Add Custom Medicine
            </button>
          </div>

          <div className="table-responsive">
            <table className="data-table schedules-table">
              <thead>
                <tr>
                  <th style={{ width: "26%" }}>Medicine</th>
                  <th style={{ width: "14%" }}>Dosage</th>
                  <th style={{ width: "18%" }}>Food Rule</th>
                  <th style={{ width: "22%" }}>Daily Slots</th>
                  <th style={{ width: "12%" }}>Duration</th>
                  <th style={{ width: "8%", textAlign: "center" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {schedules.map((s) => (
                  <tr key={s.id}>
                    <td className="cell-med-info">
                      <div className="med-info-wrapper">
                        <span className="med-avatar">💊</span>
                        <div>
                          <strong className="med-table-name">{s.medicine_name}</strong>
                          {s.document_name ? (
                            <div className="med-source-tag">From: {s.document_name}</div>
                          ) : (
                            <div className="med-source-tag manual">Custom Added</div>
                          )}
                        </div>
                      </div>
                    </td>
                    <td>
                      <span className="dosage-pill">{s.dosage || "1 dose"}</span>
                    </td>
                    <td>
                      <span className={`dose-tag meal ${s.meal_instruction}`}>
                        {s.meal_instruction === "before_food" && "⚠️ Empty Stomach"}
                        {s.meal_instruction === "after_food" && "🍽️ After Food"}
                        {s.meal_instruction === "with_food" && "🥣 With Food"}
                        {s.meal_instruction === "anytime" && "🕒 Anytime"}
                        {!["before_food", "after_food", "with_food", "anytime"].includes(s.meal_instruction) && s.meal_instruction}
                      </span>
                    </td>
                    <td>
                      <div className="table-slot-pills">
                        {s.timing_morning && (
                          <span className="time-pill morning" title="Morning 08:00 AM">
                            ☀️ Morning
                          </span>
                        )}
                        {s.timing_afternoon && (
                          <span className="time-pill afternoon" title="Afternoon 01:30 PM">
                            🌤️ Afternoon
                          </span>
                        )}
                        {s.timing_night && (
                          <span className="time-pill night" title="Night 08:30 PM">
                            🌙 Night
                          </span>
                        )}
                      </div>
                    </td>
                    <td>
                      <span className="duration-pill">⏳ {s.duration || "5 days"}</span>
                    </td>
                    <td style={{ textAlign: "center" }}>
                      <button
                        type="button"
                        className="btn-danger-ghost btn-table-delete"
                        onClick={() => handleDeleteSchedule(s.id, s.medicine_name)}
                        title="Delete reminder schedule"
                      >
                        🗑️ Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add Custom Medicine Modal */}
      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-content modal-medicine-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title-group">
                <span className="modal-icon-badge">💊</span>
                <div>
                  <h3 className="modal-title">Add Custom Medication Reminder</h3>
                  <p className="modal-sub">Set up daily dose times, meal rules, and reminders.</p>
                </div>
              </div>
              <button
                type="button"
                className="modal-close"
                onClick={() => setShowAddModal(false)}
                aria-label="Close modal"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateCustomMed} className="modal-form">
              <div className="form-group">
                <label className="form-label" htmlFor="medName">
                  Medicine Name <span className="req-star">*</span>
                </label>
                <input
                  id="medName"
                  type="text"
                  className="form-input"
                  placeholder="e.g. Paracetamol 500mg, Metformin 500mg"
                  value={customMed.medicine_name}
                  onChange={(e) =>
                    setCustomMed({ ...customMed, medicine_name: e.target.value })
                  }
                  required
                  autoFocus
                />
              </div>

              <div className="form-row-2">
                <div className="form-group">
                  <label className="form-label" htmlFor="medDosage">Dosage</label>
                  <input
                    id="medDosage"
                    type="text"
                    className="form-input"
                    placeholder="e.g. 1 tablet, 5ml syrup"
                    value={customMed.dosage}
                    onChange={(e) => setCustomMed({ ...customMed, dosage: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label" htmlFor="mealRule">Food Timing Rule</label>
                  <select
                    id="mealRule"
                    className="form-input form-select"
                    value={customMed.meal_instruction}
                    onChange={(e) =>
                      setCustomMed({ ...customMed, meal_instruction: e.target.value })
                    }
                  >
                    <option value="after_food">🍽️ After Food (खाने के बाद)</option>
                    <option value="before_food">⚠️ Before Food / Empty Stomach (खाली पेट)</option>
                    <option value="with_food">🥣 With Food (भोजन के साथ)</option>
                    <option value="anytime">🕒 Anytime</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Daily Dose Slots <span className="req-star">*</span>
                </label>
                <div className="slots-toggle-grid">
                  <label className={`slot-toggle-card ${customMed.timing_morning ? "active" : ""}`}>
                    <input
                      type="checkbox"
                      className="sr-only"
                      checked={customMed.timing_morning}
                      onChange={(e) =>
                        setCustomMed({ ...customMed, timing_morning: e.target.checked })
                      }
                    />
                    <div className="slot-toggle-header">
                      <span className="slot-emoji">☀️</span>
                      <strong className="slot-name">Morning</strong>
                    </div>
                    <span className="slot-time">08:00 AM</span>
                    <span className="slot-check-indicator">{customMed.timing_morning ? "✓ Selected" : "+ Add"}</span>
                  </label>

                  <label className={`slot-toggle-card ${customMed.timing_afternoon ? "active" : ""}`}>
                    <input
                      type="checkbox"
                      className="sr-only"
                      checked={customMed.timing_afternoon}
                      onChange={(e) =>
                        setCustomMed({ ...customMed, timing_afternoon: e.target.checked })
                      }
                    />
                    <div className="slot-toggle-header">
                      <span className="slot-emoji">🌤️</span>
                      <strong className="slot-name">Afternoon</strong>
                    </div>
                    <span className="slot-time">01:30 PM</span>
                    <span className="slot-check-indicator">{customMed.timing_afternoon ? "✓ Selected" : "+ Add"}</span>
                  </label>

                  <label className={`slot-toggle-card ${customMed.timing_night ? "active" : ""}`}>
                    <input
                      type="checkbox"
                      className="sr-only"
                      checked={customMed.timing_night}
                      onChange={(e) =>
                        setCustomMed({ ...customMed, timing_night: e.target.checked })
                      }
                    />
                    <div className="slot-toggle-header">
                      <span className="slot-emoji">🌙</span>
                      <strong className="slot-name">Night</strong>
                    </div>
                    <span className="slot-time">08:30 PM</span>
                    <span className="slot-check-indicator">{customMed.timing_night ? "✓ Selected" : "+ Add"}</span>
                  </label>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="medDuration">Course Duration</label>
                <div className="duration-input-wrapper">
                  <input
                    id="medDuration"
                    type="text"
                    className="form-input"
                    placeholder="e.g. 5 days, 1 month, Ongoing"
                    value={customMed.duration}
                    onChange={(e) => setCustomMed({ ...customMed, duration: e.target.value })}
                  />
                  <div className="duration-quick-chips">
                    {["3 days", "5 days", "7 days", "14 days", "1 month", "Ongoing"].map((d) => (
                      <button
                        key={d}
                        type="button"
                        className={`chip-btn ${customMed.duration === d ? "chip-active" : ""}`}
                        onClick={() => setCustomMed({ ...customMed, duration: d })}
                      >
                        {d}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="medNotes">Doctor Notes / Special Instructions</label>
                <textarea
                  id="medNotes"
                  className="form-input form-textarea"
                  rows={2}
                  placeholder="e.g. Take with warm water. Avoid milk or citrus."
                  value={customMed.purpose_or_notes}
                  onChange={(e) =>
                    setCustomMed({ ...customMed, purpose_or_notes: e.target.value })
                  }
                />
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => setShowAddModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary btn-save-med">
                  <span>✓</span> Save Medicine Reminder
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
