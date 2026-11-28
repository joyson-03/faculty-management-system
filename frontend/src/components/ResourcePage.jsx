import { useCallback, useEffect, useState } from "react";
import api, { downloadFile, errorMessage } from "../api.js";
import { useAuth } from "../auth.jsx";
import { allows, formatValue } from "./format.js";
import RecordForm from "./RecordForm.jsx";

const PAGE_SIZE = 15;

export default function ResourcePage({ config }) {
  const { user } = useAuth();
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null); // null = closed, {} = new, row = edit
  const [version, setVersion] = useState(0);

  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const timer = setTimeout(async () => {
      try {
        const { data } = await api.get(config.endpoint, { params: { page, page_size: PAGE_SIZE, search: search || undefined } });
        if (!cancelled) { setRows(data.results); setCount(data.count); setError(""); }
      } catch (e) {
        if (!cancelled) setError(errorMessage(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, search ? 250 : 0);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [config.endpoint, page, search, version]);

  async function remove(row) {
    if (!window.confirm(`${config.removeLabel || "Delete"} this record? This can't be undone.`)) return;
    try {
      await api.delete(`${config.endpoint}${row.id}/`);
      reload();
    } catch (e) {
      window.alert(errorMessage(e));
    }
  }

  async function download(row) {
    try {
      await downloadFile(`${config.endpoint}${row.id}/download/`, row.original_filename || "download");
    } catch (e) {
      window.alert(errorMessage(e));
    }
  }

  const canCreate = allows(config.can?.create, user);
  const pages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const hasActions = rows.some((r) =>
    allows(config.can?.edit, user, r) || allows(config.can?.remove, user, r) || config.download ||
    config.rowActions?.some((a) => a.show(user, r))
  );

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{config.title}</h1>
          {config.intro && <p className="muted">{config.intro}</p>}
        </div>
        {canCreate && <button className="btn btn-primary" onClick={() => setEditing({})}>{config.createLabel || `Add ${config.title.toLowerCase()}`}</button>}
      </header>

      <div className="toolbar">
        <input
          type="search" placeholder={`Search ${config.title.toLowerCase()}`} value={search} aria-label="Search"
          onChange={(e) => { setPage(1); setSearch(e.target.value); }}
        />
        <span className="muted">{count} {count === 1 ? "record" : "records"}</span>
      </div>

      {error && <p className="form-error" role="alert">{error}</p>}

      <div className="table-wrap" aria-busy={loading}>
        <table>
          <thead>
            <tr>
              {config.columns.map((c) => <th key={c.key}>{c.label}</th>)}
              {hasActions && <th className="actions-col"><span className="sr-only">Actions</span></th>}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                {config.columns.map((c) => (
                  <td key={c.key}>{c.render ? c.render(row) : formatValue(row[c.key], c.format)}</td>
                ))}
                {hasActions && (
                  <td className="actions-col">
                    {config.download && row.has_file && <button className="link-btn" onClick={() => download(row)}>Download</button>}
                    {config.rowActions?.filter((a) => a.show(user, row)).map((a) => (
                      <button key={a.label} className="link-btn" onClick={async () => { await a.run(row); reload(); }}>{a.label}</button>
                    ))}
                    {allows(config.can?.edit, user, row) && <button className="link-btn" onClick={() => setEditing(row)}>Edit</button>}
                    {allows(config.can?.remove, user, row) && <button className="link-btn danger" onClick={() => remove(row)}>{config.removeLabel || "Delete"}</button>}
                  </td>
                )}
              </tr>
            ))}
            {!loading && rows.length === 0 && (
              <tr>
                <td colSpan={config.columns.length + 1} className="empty">
                  {search ? `Nothing matches "${search}".` : canCreate ? `No ${config.title.toLowerCase()} yet. Use the button above to add the first one.` : `No ${config.title.toLowerCase()} to show yet.`}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {pages > 1 && (
        <nav className="pager" aria-label="Pagination">
          <button className="btn btn-ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button className="btn btn-ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </nav>
      )}

      {editing && (
        <RecordForm
          config={config} row={editing.id ? editing : null}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }}
        />
      )}
    </section>
  );
}
