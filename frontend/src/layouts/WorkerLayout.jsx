import { WorkspaceFrame } from "./WorkspaceFrame";
import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
export default function WorkerLayout() {
  const { user } = useAuth();
  return user.worker_profile?.onboarding_completed ? (
    <WorkspaceFrame mode="worker">
      <Outlet />
    </WorkspaceFrame>
  ) : (
    <Navigate to="/onboarding/worker" replace />
  );
}
