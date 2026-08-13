import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import LanguageStrip from "../components/LanguageStrip";

const INITIAL = {
  username: "",
  password: "",
  first_name: "",
  last_name: "",
  email: "",
  phone: "",
  dob: "",
  gender: "",
  language_preference: "English",
};

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(form);
      navigate("/login");
    } catch (err) {
      setError(err.message || "Couldn't create your account. Check your details and try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-screen">
      <div className="auth-hero">
        <div className="brand">
          <div className="brand-mark">H</div>
          <div className="brand-name">Chart</div>
        </div>
        <div>
          <h1 className="auth-headline">
            One place for every <em>report</em>, in words that make sense.
          </h1>
          <p className="auth-dek">
            Tell us a bit about you so we can tailor documents to your preferred
            language once translation goes live.
          </p>
        </div>
        <LanguageStrip />
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <h2>Create your account</h2>
          <p className="auth-switch">
            Already registered? <Link to="/login">Log in</Link>
          </p>

          {error && <div className="form-error">{error}</div>}

          <form onSubmit={onSubmit}>
            <div className="field-row">
              <div className="field">
                <label htmlFor="first_name">First name</label>
                <input id="first_name" name="first_name" value={form.first_name} onChange={onChange} />
              </div>
              <div className="field">
                <label htmlFor="last_name">Last name</label>
                <input id="last_name" name="last_name" value={form.last_name} onChange={onChange} />
              </div>
            </div>

            <div className="field">
              <label htmlFor="username">Username</label>
              <input id="username" name="username" value={form.username} onChange={onChange} required />
            </div>

            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                value={form.password}
                onChange={onChange}
                required
              />
            </div>

            <div className="field-row">
              <div className="field">
                <label htmlFor="email">Email</label>
                <input id="email" name="email" type="email" value={form.email} onChange={onChange} />
              </div>
              <div className="field">
                <label htmlFor="phone">Phone</label>
                <input id="phone" name="phone" value={form.phone} onChange={onChange} required />
              </div>
            </div>

            <div className="field-row">
              <div className="field">
                <label htmlFor="dob">Date of birth</label>
                <input id="dob" name="dob" type="date" value={form.dob} onChange={onChange} />
              </div>
              <div className="field">
                <label htmlFor="gender">Gender</label>
                <select id="gender" name="gender" value={form.gender} onChange={onChange}>
                  <option value="">Prefer not to say</option>
                  <option value="F">Female</option>
                  <option value="M">Male</option>
                  <option value="O">Other</option>
                </select>
              </div>
            </div>

            <div className="field">
              <label htmlFor="language_preference">Preferred language</label>
              <input
                id="language_preference"
                name="language_preference"
                value={form.language_preference}
                onChange={onChange}
              />
            </div>

            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Creating account\u2026" : "Create account"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
