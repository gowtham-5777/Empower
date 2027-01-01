import { WorkspaceFrame } from "./WorkspaceFrame";
import { Navigate, useParams } from "react-router-dom";
import { LayoutDashboard, Files, Scale, Users, History } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Audit, Inspector } from "../pages/Activity";
import Console from "../pages/Admin";
import "../admin.css";
const pages = {
  dashboard: ["Dashboard", LayoutDashboard],
  verifications: ["Verifications", Files],
  disputes: ["Dispute courtroom", Scale],
  moderation: ["Moderation", Users],
  "audit-logs": ["Activity & Audit", History],
};
export default function AdminLayout() {
  const { user } = useAuth(),
    section = useParams()["*"];
  if (!user.is_admin) return <Navigate replace to="/login" />;
  const id = /^users\/(\d+)$/.exec(section)?.[1];
  if (!id && !Object.hasOwn(pages, section))
    return <Navigate replace to="/admin/dashboard" />;
  return (
    <WorkspaceFrame mode="admin" sections={pages}>
      <small>OPERATIONS</small>
      <h1>{id ? "User 360\u00b0 Inspector" : pages[section][0]}</h1>
      {id ? (
        <Inspector key={id} userId={id} current={user.id} />
      ) : section === "audit-logs" ? (
        <Audit />
      ) : (
        <Console key={section} section={section} />
      )}
    </WorkspaceFrame>
  );
}
