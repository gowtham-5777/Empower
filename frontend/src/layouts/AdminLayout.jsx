import { WorkspaceFrame } from "./WorkspaceFrame";
import { Navigate, useParams } from "react-router-dom";
import { LayoutDashboard, Files, Scale, Users, History } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import Console from "../pages/Admin";
import "../admin.css";
const pages = {
  dashboard: ["Dashboard", LayoutDashboard],
  verifications: ["Verifications", Files],
  disputes: ["Dispute courtroom", Scale],
  moderation: ["Moderation", Users],
  "audit-logs": ["Audit logs", History],
};
export default function AdminLayout() {
  const { user } = useAuth(),
    section = useParams()["*"];
  if (!user.is_admin) return <Navigate replace to="/login" />;
  if (!Object.hasOwn(pages, section))
    return <Navigate replace to="/admin/dashboard" />;
  return (
    <WorkspaceFrame mode="admin" sections={pages}>
      <small>EMPOWER / OPERATIONS</small>
      <h1>{pages[section][0]}</h1>
      <Console key={section} section={section} />
    </WorkspaceFrame>
  );
}
