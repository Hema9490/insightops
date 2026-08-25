import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  if (!user) return null;

  return (
    <nav style={{ display: "flex", gap: 16, padding: "12px 24px", borderBottom: "1px solid #ddd" }}>
      <strong>InsightOps</strong>
      <Link to="/dashboard">Dashboard</Link>
      <Link to="/orders">Orders</Link>
      {user.role === "admin" && <Link to="/admin">Admin</Link>}
      <span style={{ marginLeft: "auto" }}>
        {user.email} ({user.role})
      </span>
      <button onClick={() => { logout(); navigate("/login"); }}>Logout</button>
    </nav>
  );
}
