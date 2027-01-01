import { TrustPage } from "./pages/TrustPages";
import { Recovery } from "./pages/Recovery";
import Security from "./pages/Security";
import Public from "./pages/Public";
import Verification from "./pages/Verification";
import { lazy, Suspense } from "react";
import Engagements from "./pages/Engagements";
import Messages from "./pages/Messages";
import "./work.css";
import Dashboard from "./pages/worker/Dashboard";
import Jobs from "./pages/worker/Jobs";
import Applications from "./pages/worker/Applications";
import EmployerJobs from "./pages/employer/Jobs";
import JobForm from "./pages/employer/JobForm";
import Applicants from "./pages/employer/Applicants";
import "./market.css";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AuthProvider, Protected } from "./context/AuthContext";
import WorkerLayout from "./layouts/WorkerLayout";
import EmployerLayout from "./layouts/EmployerLayout";
import AuthPage from "./pages/auth/AuthPage";
import Onboarding from "./pages/onboarding/Onboarding";
const AdminLayout = lazy(() => import("./layouts/AdminLayout"));

function RoutedApp() {
  const location = useLocation();
  return (
    <Routes>
      {["terms", "privacy", "sandbox-policy", "pricing"].map((page) => (
        <Route
          key={page}
          path={"/" + page}
          element={<TrustPage page={page} />}
        />
      ))}
      <Route path="/" element={<Public home />} />
      <Route
        path="/settings/security"
        element={
          <Protected>
            <Security />
          </Protected>
        }
      />
      <Route path="/jobs" element={<Public key="browse" />} />
      <Route
        path="/admin/*"
        element={
          <Protected>
            <Suspense
              fallback={
                <div
                  className="skeleton"
                  role="status"
                  aria-label="Loading admin console"
                />
              }
            >
              <AdminLayout />
            </Suspense>
          </Protected>
        }
      />
      <Route path="/login" element={<AuthPage key={location.pathname} />} />
      <Route
        path="/register"
        element={<AuthPage register key={location.pathname} />}
      />
      <Route
        path="/onboarding/:mode"
        element={
          <Protected>
            <Onboarding key={location.pathname} />
          </Protected>
        }
      />
      <Route
        path="/worker"
        element={
          <Protected>
            <WorkerLayout />
          </Protected>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="verification" element={<Verification role="worker" />} />
        <Route path="jobs" element={<Jobs />} />
        <Route path="engagements" element={<Engagements role="worker" />} />
        <Route path="messages" element={<Messages role="worker" />} />
        <Route path="applications" element={<Applications />} />
      </Route>
      <Route
        path="/employer"
        element={
          <Protected>
            <EmployerLayout />
          </Protected>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route
          path="dashboard"
          element={<EmployerJobs key="dashboard" dashboard />}
        />
        <Route path="jobs" element={<EmployerJobs key="jobs" />} />
        <Route path="verification" element={<Verification role="employer" />} />
        <Route path="engagements" element={<Engagements role="employer" />} />
        <Route path="messages" element={<Messages role="employer" />} />
        <Route path="jobs/new" element={<JobForm />} />
        <Route path="jobs/:id/edit" element={<JobForm />} />
        <Route path="jobs/:id/applicants" element={<Applicants />} />
      </Route>
      <Route path="*" element={<Recovery />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <RoutedApp />
    </AuthProvider>
  );
}
