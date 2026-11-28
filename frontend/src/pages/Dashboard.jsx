import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import { useAuth } from "../auth.jsx";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/dashboard/").then((r) => setData(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);

  const canSchedule = ["ADMIN", "HOD", "FACULTY"].includes(user.role);

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{greeting()}, {user.first_name || user.username}</h1>
          <p className="muted">Here is where things stand today.</p>
        </div>
      </header>
      {error && <p className="form-error" role="alert">{error}</p>}
      {data && (
        <>
          <dl className="figures">
            {data.stats.map((s) => (
              <div key={s.label}>
                <dd>{s.value}</dd>
                <dt>{s.label}</dt>
              </div>
            ))}
          </dl>
          <h2 className="section-title">Upcoming lectures</h2>
          {data.upcoming.length === 0 ? (
            <p className="empty-block">
              No lectures are scheduled.{canSchedule && <> <Link to="/schedules">Add one under Schedules.</Link></>}
            </p>
          ) : (
            <ol className="timetable">
              {data.upcoming.map((l) => {
                const start = new Date(l.start);
                const end = new Date(l.end);
                const time = (d) => d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
                return (
                  <li key={l.id}>
                    <time dateTime={l.start} className="when">
                      <strong>{start.getDate()}</strong>
                      <span>{start.toLocaleString([], { month: "short", weekday: "short" })}</span>
                    </time>
                    <div>
                      <p className="what">{l.course}</p>
                      <p className="muted">{time(start)} to {time(end)}, room {l.room}, {l.faculty}{l.topic ? `, ${l.topic}` : ""}</p>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
        </>
      )}
    </section>
  );
}
