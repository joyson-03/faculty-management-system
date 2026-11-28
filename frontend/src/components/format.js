const pad = (n) => String(n).padStart(2, "0");

export function formatValue(value, format) {
  if (value === null || value === undefined || value === "") return "-";
  if (format === "datetime") return new Date(value).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  if (format === "date") return new Date(`${value}T00:00:00`).toLocaleDateString([], { dateStyle: "medium" });
  return String(value);
}

/** ISO string -> value for <input type="datetime-local"> in the browser's timezone. */
export function toLocalInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export const allows = (rule, user, row) => (Array.isArray(rule) ? rule.includes(user.role) : typeof rule === "function" ? rule(user, row) : false);
