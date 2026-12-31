import { useAuth, workspacePath } from "../context/AuthContext";
import { Link } from "react-router-dom";
import { ArrowLeftRight } from "lucide-react";
export default function WorkspaceSwitcher({ mode }) {
  const { user } = useAuth();
  const other = mode === "worker" ? "employer" : "worker";
  return (
    <>
      {mode === "admin" && (
        <Link className="switcher" to={workspacePath(user, "employer")}>
          Switch to employer
        </Link>
      )}
      {user.is_admin && mode !== "admin" && (
        <Link to="/admin/dashboard">Admin Console</Link>
      )}
      <Link className="switcher" to={workspacePath(user, other)}>
        <ArrowLeftRight size={16} />
        <span>Switch to {other}</span>
      </Link>
    </>
  );
}
