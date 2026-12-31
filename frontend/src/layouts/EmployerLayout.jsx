import { WorkspaceFrame } from "./WorkspaceFrame";
import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
export default function EmployerLayout() {
  const { user } = useAuth();
  return user.employer_profile?.onboarding_completed ? (
    <WorkspaceFrame mode="employer">
      <Outlet />
    </WorkspaceFrame>
  ) : (
    <Navigate to="/onboarding/employer" replace />
  );
}
