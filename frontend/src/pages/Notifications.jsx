import { useCallback, useEffect, useState } from "react";
import api, { errorMessage } from "../api.js";
import { formatValue } from "../components/format.js";

export default function Notifications() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    api.get("/notifications/", { params: { page_size: 50 } })
      .then(({ data }) => setItems(data.results))
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
    window.dispatchEvent(new Event("fms:notifications"));
  }, []);

  useEffect(load, [load]);

  const markRead = (id) => api.post(`/notifications/${id}/read/`).then(load);
  const markAll = () => api.post("/notifications/read_all/").then(load);

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>Notifications</h1>
          <p className="muted">Timetable changes and leave decisions appear here.</p>
        </div>
        {items.some((n) => !n.is_read) && <button className="btn btn-ghost" onClick={markAll}>Mark all as read</button>}
      </header>
      {error && <p className="form-error" role="alert">{error}</p>}
      {!loading && items.length === 0 && <p className="empty-block">You're all caught up.</p>}
      <ul className="notice-list">
        {items.map((n) => (
          <li key={n.id} className={n.is_read ? "read" : "unread"}>
            <div>
              <p className="what">{n.title}</p>
              {n.message && <p>{n.message}</p>}
              <p className="muted">{formatValue(n.created_at, "datetime")}</p>
            </div>
            {!n.is_read && <button className="link-btn" onClick={() => markRead(n.id)}>Mark as read</button>}
          </li>
        ))}
      </ul>
    </section>
  );
}
