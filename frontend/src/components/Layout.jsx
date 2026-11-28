import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import api from "../api.js";
import { useAuth } from "../auth.jsx";
import { RESOURCES } from "../resources.jsx";

const GROUPS = ["People", "Teaching", "Faculty work"];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let alive = true;
    const poll = () => api.get("/notifications/unread_count/").then(({ data }) => alive && setUnread(data.count)).catch(() => {});
    poll();
    const timer = setInterval(poll, 60000);
    window.addEventListener("fms:notifications", poll);
    return () => { alive = false; clearInterval(timer); window.removeEventListener("fms:notifications", poll); };
  }, []);

  const visible = RESOURCES.filter((r) => r.roles.includes(user.role));

  return (
    <div className="shell">
      <aside className="sidebar">
        <NavLink to="/" className="brand">Faculty<br />Management</NavLink>
        <nav aria-label="Main">
          <NavLink to="/" end className="nav-link">Dashboard</NavLink>
          {GROUPS.map((group) => {
            const items = visible.filter((r) => r.group === group);
            if (!items.length) return null;
            return (
              <div key={group} className="nav-group">
                <p>{group}</p>
                {items.map((r) => <NavLink key={r.key} to={r.path} className="nav-link">{r.title}</NavLink>)}
              </div>
            );
          })}
        </nav>
      </aside>
      <div className="main">
        <header className="topbar">
          <button className="link-btn" onClick={() => navigate("/notifications")}>
            Notifications{unread > 0 && <span className="count">{unread}</span>}
          </button>
          <button className="link-btn" onClick={() => navigate("/account")}>{user.full_name || user.username}</button>
          <button className="btn btn-ghost" onClick={() => logout().then(() => navigate("/login"))}>Sign out</button>
        </header>
        <main className="content"><Outlet /></main>
      </div>
    </div>
  );
}
