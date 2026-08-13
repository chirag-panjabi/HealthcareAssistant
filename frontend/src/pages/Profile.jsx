import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { api } from "../api/client";

export default function Profile() {
  const { user, refreshProfile, logout } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    email: user?.email || "",
    phone: user?.phone || "",
    dob: user?.dob || "",
    gender: user?.gender || "",
    language_preference: user?.language_preference || "English",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSave = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await api.updateProfile(form);
      await refreshProfile();
      setToast("Profile updated");
      setTimeout(() => setToast(""), 2500);
    } catch (err) {
      setError(err.message || "Couldn't save your changes.");
    } finally {
      setSaving(false);
    }
  };

  const onDeactivate = async () => {
    if (!confirm("Deactivate your account? You'll be logged out immediately.")) return;
    await api.deactivateAccount();
    logout();
    navigate("/login");
  };

  if (!user) return null;

  return (
    <div>
      <div className="page-header">
        <div className="page-eyebrow">03 &middot; Patient record</div>
        <h1>Profile</h1>
        <p className="page-sub">
          This is what's on file. Update it any time &mdash; your preferred language is
          what we'll use once translated summaries are ready.
        </p>
      </div>

      {error && <div className="form-error">{error}</div>}

      <div className="card">
        <form onSubmit={onSave}>
          <div className="profile-grid">
            <div className="field">
              <label htmlFor="first_name">First name</label>
              <input id="first_name" name="first_name" value={form.first_name} onChange={onChange} />
            </div>
            <div className="field">
              <label htmlFor="last_name">Last name</label>
              <input id="last_name" name="last_name" value={form.last_name} onChange={onChange} />
            </div>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input id="email" name="email" type="email" value={form.email} onChange={onChange} />
            </div>
            <div className="field">
              <label htmlFor="phone">Phone</label>
              <input id="phone" name="phone" value={form.phone} onChange={onChange} />
            </div>
            <div className="field">
              <label htmlFor="dob">Date of birth</label>
              <input id="dob" name="dob" type="date" value={form.dob || ""} onChange={onChange} />
            </div>
            <div className="field">
              <label htmlFor="gender">Gender</label>
              <select id="gender" name="gender" value={form.gender || ""} onChange={onChange}>
                <option value="">Prefer not to say</option>
                <option value="F">Female</option>
                <option value="M">Male</option>
                <option value="O">Other</option>
              </select>
            </div>
            <div className="field full">
              <label htmlFor="language_preference">Preferred language</label>
              <input
                id="language_preference"
                name="language_preference"
                value={form.language_preference}
                onChange={onChange}
              />
            </div>
          </div>

          <button className="btn-primary" type="submit" style={{ width: "auto" }} disabled={saving}>
            {saving ? "Saving\u2026" : "Save changes"}
          </button>
        </form>

        <div className="danger-zone">
          <h3>Deactivate account</h3>
          <p>Your record and documents stay on file, but you'll be signed out and unable to log back in until it's reactivated.</p>
          <button className="btn-danger" onClick={onDeactivate}>
            Deactivate account
          </button>
        </div>
      </div>

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
