import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function RequireAuth({ children }) {
  const { status } = useAuth();

  if (status === "checking") {
    return <div className="center-screen">Loading\u2026</div>;
  }

  if (status === "anon") {
    return <Navigate to="/login" replace />;
  }

  return children;
}
