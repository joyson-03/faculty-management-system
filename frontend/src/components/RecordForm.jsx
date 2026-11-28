import { useEffect, useState } from "react";
import api, { errorMessage, fieldErrors } from "../api.js";
import { useAuth } from "../auth.jsx";
import { toLocalInput } from "./format.js";
import Modal from "./Modal.jsx";

const TEXTUAL = new Set(["text", "email", "url", "textarea", "password"]);

function initialValues(fields, row) {
  const values = {};
  for (const f of fields) {
    if (f.type === "file") values[f.name] = null;
    else if (!row) values[f.name] = f.defaultValue ?? "";
    else if (f.type === "datetime-local") values[f.name] = toLocalInput(row[f.name]);
    else if (f.type === "password") values[f.name] = "";
    else values[f.name] = row[f.name] ?? "";
  }
  return values;
}

export default function RecordForm({ config, row, onClose, onSaved }) {
  const { user } = useAuth();
  const editing = Boolean(row);
  const isAdmin = user.role === "ADMIN";
  const fields = config.fields.filter((f) =>
    !(f.createOnly && editing) && !(f.adminOnly && editing && !isAdmin) && !f.hideFor?.includes(user.role)
  );
  const [values, setValues] = useState(() => initialValues(fields, row));
  const [options, setOptions] = useState({});
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fields.filter((f) => f.optionsFrom).forEach((f) => {
      api.get(f.optionsFrom.endpoint, { params: { page_size: 100 } }).then(({ data }) =>
        setOptions((prev) => ({ ...prev, [f.name]: data.results.map((r) => ({ value: r.id, label: f.optionsFrom.label(r) })) }))
      );
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const set = (name, value) => setValues((prev) => ({ ...prev, [name]: value }));

  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setErrors({});
    setFormError("");
    const body = {};
    for (const f of fields) {
      const value = values[f.name];
      if (f.type === "file") { if (value) body[f.name] = value; continue; }
      if (f.type === "password" && !value) continue;
      if (value === "" && !TEXTUAL.has(f.type || "text")) continue; // empty number/date/select: leave out
      body[f.name] = value;
    }
    const hasFile = fields.some((f) => f.type === "file" && body[f.name]);
    let payload = body;
    if (hasFile) {
      payload = new FormData();
      Object.entries(body).forEach(([k, v]) => payload.append(k, v));
    }
    try {
      if (editing) await api.patch(`${config.endpoint}${row.id}/`, payload);
      else await api.post(config.endpoint, payload);
      onSaved();
    } catch (e) {
      const byField = fieldErrors(e);
      setErrors(byField);
      const unmatched = !Object.keys(byField).some((k) => fields.some((f) => f.name === k));
      setFormError(unmatched || !Object.keys(byField).length ? (byField.non_field_errors || errorMessage(e)) : "Fix the highlighted fields and try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal title={editing ? `Edit ${config.title.toLowerCase()}` : config.createLabel || `Add ${config.title.toLowerCase()}`} onClose={onClose}>
      <form onSubmit={submit} className="form-grid" noValidate={false}>
        {formError && <p className="form-error" role="alert">{formError}</p>}
        {fields.map((f) => {
          const id = `f-${f.name}`;
          const common = { id, name: f.name, required: f.required && !(editing && f.type === "password"), "aria-invalid": Boolean(errors[f.name]) };
          let input;
          if (f.type === "select") {
            const opts = f.options || options[f.name] || [];
            input = (
              <select {...common} value={values[f.name]} onChange={(e) => set(f.name, e.target.value)}>
                <option value="">Select...</option>
                {opts.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            );
          } else if (f.type === "textarea") {
            input = <textarea {...common} rows={3} value={values[f.name]} onChange={(e) => set(f.name, e.target.value)} />;
          } else if (f.type === "file") {
            input = <input {...common} type="file" accept={f.accept} required={f.required && !editing} onChange={(e) => set(f.name, e.target.files[0] || null)} />;
          } else {
            input = (
              <input
                {...common} type={f.type || "text"} placeholder={f.placeholder} value={values[f.name]}
                autoComplete={f.type === "password" ? "new-password" : "off"}
                onChange={(e) => set(f.name, e.target.value)}
              />
            );
          }
          return (
            <div key={f.name} className={`field ${f.type === "textarea" ? "wide" : ""}`}>
              <label htmlFor={id}>{f.label}</label>
              {input}
              {f.help && !errors[f.name] && <small>{editing && f.type === "password" ? "Leave blank to keep the current password." : f.help}</small>}
              {errors[f.name] && <small className="field-error">{errors[f.name]}</small>}
            </div>
          );
        })}
        <footer className="form-actions">
          <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? "Saving..." : "Save"}</button>
        </footer>
      </form>
    </Modal>
  );
}
