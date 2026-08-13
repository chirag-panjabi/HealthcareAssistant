import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import LanguageStrip from "../components/LanguageStrip";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(form.username, form.password);
      navigate("/documents");
    } catch (err) {
      setError(err.message || "Couldn't log in. Check your username and password.");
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
            Your medical records, <em>explained</em> in your language.
          </h1>
          <p className="auth-dek">
            Upload prescriptions and reports. Chart will read, translate, and read them
            back to you &mdash; starting with keeping them safe in one place.
          </p>
        </div>
        <LanguageStrip />
      </div>

      <div className="auth-panel">
        <div className="auth-card">
          <h2>Welcome back</h2>
          <p className="auth-switch">
            New to Chart? <Link to="/register">Create an account</Link>
          </p>

          {error && <div className="form-error">{error}</div>}

          <form onSubmit={onSubmit}>
            <div className="field">
              <label htmlFor="username">Username</label>
              <input
                id="username"
                name="username"
                autoComplete="username"
                value={form.username}
                onChange={onChange}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={form.password}
                onChange={onChange}
                required
              />
            </div>
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Logging in\u2026" : "Log in"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
