import { useState } from "react";
import api, { errorMessage, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";

const ROLE_LABEL = { ADMIN: "Admin", HOD: "Head of department", FACULTY: "Faculty", STUDENT: "Student" };

export default function Account() {
  const { user } = useAuth();
  const [form, setForm] = useState({ old_password: "", new_password: "" });
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setErrors({}); setMessage(""); setError("");
    try {
      await api.post("/auth/change-password/", form);
      setForm({ old_password: "", new_password: "" });
      setMessage("Password changed.");
    } catch (e) {
      const byField = fieldErrors(e);
      setErrors(byField);
      if (!Object.keys(byField).length) setError(errorMessage(e));
    }
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{user.full_name || user.username}</h1>
          <p className="muted">{ROLE_LABEL[user.role]}, signed in as {user.username}</p>
        </div>
      </header>
      <form className="form-grid narrow" onSubmit={submit}>
        <h2 className="section-title wide">Change password</h2>
        {message && <p className="form-ok wide" role="status">{message}</p>}
        {error && <p className="form-error wide" role="alert">{error}</p>}
        <div className="field wide">
          <label htmlFor="old">Current password</label>
          <input id="old" type="password" autoComplete="current-password" required value={form.old_password} onChange={(e) => setForm({ ...form, old_password: e.target.value })} />
          {errors.old_password && <small className="field-error">{errors.old_password}</small>}
        </div>
        <div className="field wide">
          <label htmlFor="new">New password</label>
          <input id="new" type="password" autoComplete="new-password" required value={form.new_password} onChange={(e) => setForm({ ...form, new_password: e.target.value })} />
          <small>At least 10 characters. Not a common password.</small>
          {errors.new_password && <small className="field-error">{errors.new_password}</small>}
        </div>
        <footer className="form-actions wide"><button className="btn btn-primary">Change password</button></footer>
      </form>
    </section>
  );
}
