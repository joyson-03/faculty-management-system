import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import Layout from "./components/Layout.jsx";
import ResourcePage from "./components/ResourcePage.jsx";
import Account from "./pages/Account.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Login from "./pages/Login.jsx";
import Notifications from "./pages/Notifications.jsx";
import { RESOURCES } from "./resources.jsx";

function Protected({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="boot">Loading...</p>;
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Dashboard />} />
        {RESOURCES.filter((r) => !user || r.roles.includes(user.role)).map((r) => (
          <Route key={r.key} path={r.path} element={<ResourcePage key={r.key} config={r} />} />
        ))}
        <Route path="notifications" element={<Notifications />} />
        <Route path="account" element={<Account />} />
        <Route path="*" element={<p className="empty-block">That page doesn't exist. Use the menu to get back on track.</p>} />
      </Route>
    </Routes>
  );
}
