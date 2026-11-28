import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { errorMessage } from "../api.js";
import { useAuth } from "../auth.jsx";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
// A decorative week: filled cells are lectures. Purely visual.
const GRID = [
  ["CS101", "", "MA204", "", "CS101"],
  ["", "EC210", "", "CS102", ""],
  ["MA204", "", "", "EC210", "CS102"],
  ["", "CS102", "CS101", "", ""],
];

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(username.trim(), password);
      navigate("/");
    } catch (e) {
      setError(e.response?.status === 401 ? "That username and password don't match. Check them and try again." : errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <form className="login-form" onSubmit={submit}>
        <h1>Faculty Management</h1>
        <p className="muted">Sign in to manage timetables, publications, results and leave.</p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="field">
          <label htmlFor="username">Username</label>
          <input id="username" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required autoFocus />
        </div>
        <div className="field">
          <label htmlFor="password">Password</label>
          <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        <button className="btn btn-primary" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
      </form>
      <div className="login-art" aria-hidden="true">
        <div className="week">
          {DAYS.map((d) => <span key={d} className="week-day">{d}</span>)}
          {GRID.flat().map((cell, i) => <span key={i} className={cell ? "slot filled" : "slot"}>{cell}</span>)}
        </div>
      </div>
    </div>
  );
}
