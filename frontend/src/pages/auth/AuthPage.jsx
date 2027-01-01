import BrandLogo from "../../components/common/BrandLogo";
import { useToast } from "../../context/ToastContext";
import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { useAuth, workspacePath } from "../../context/AuthContext";
import { authenticate } from "../../services/authService";
import { api, errorMessage } from "../../services/api";
const demos = [
  ["Verified Worker", "worker"],
  ["Individual Employer", "individual"],
  ["Organization / Bulk Employer", "organization"],
];

export default function AuthPage({ register = false }) {
  const [params] = useSearchParams();
  const track = register && params.get("track");
  const client = useQueryClient(),
    navigate = useNavigate(),
    { user, signingOut } = useAuth();
  const toast = useToast();
  const [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [phone, setPhone] = useState("");
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  if (user)
    return (
      <Navigate
        to={
          user.is_admin
            ? "/admin/dashboard"
            : user.employer_profile && !user.worker_profile
              ? workspacePath(user, "employer")
              : workspacePath(user, "worker")
        }
        replace
      />
    );
  async function submit(event, role) {
    event.preventDefault();
    if (signingOut || busy) return;
    setBusy(true);
    setError("");
    try {
      const { data } = role
        ? await api.post("/auth/demo/" + role)
        : await authenticate(register, {
            email,
            password,
            ...(register ? { phone } : {}),
          });
      await client.cancelQueries({ queryKey: ["me"] });
      client.clear();
      toast("Signed in successfully.");
      client.setQueryData(["me"], data);
      navigate(
        ["organization", "individual"].includes(track)
          ? "/onboarding/employer?tier=" + track
          : data.is_admin
            ? "/admin/dashboard"
            : role === "organization" ||
                role === "individual" ||
                (data.employer_profile && !data.worker_profile)
              ? workspacePath(data, "employer")
              : workspacePath(data, "worker"),
        { replace: true },
      );
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth-page">
      <section className="auth-story">
        <div className="story-content">
          <span className="story-tag">
            CONNECTING PEOPLE. CREATING OPPORTUNITIES.
          </span>
          <h1>
            Good work.
            <br />
            Brighter futures.
          </h1>
          <p>
            Bring your skills. Find your people.
            <br />
            Build what comes next.
          </p>
          <div className="city-list">
            Hyderabad · Chennai · Bangalore
            <br />
            Delhi · Mumbai
          </div>
        </div>
        <p className="story-footer">One community. Countless possibilities.</p>
      </section>
      <main className="auth-main">
        <div className="auth-form">
          <Link
            style={{
              display: "flex",
              justifyContent: "center",
              marginBottom: 24,
            }}
            to="/"
          >
            <BrandLogo />
          </Link>
          <span className="eyebrow">YOUR NEXT CHAPTER</span>
          <h1>{register ? "Create your account" : "Welcome back"}</h1>
          <p className="lead">
            {register
              ? "Portfolio sandbox. Use fictional details and synthetic documents only."
              : "Sign in to your EMPOWER workspace."}
          </p>
          <form onSubmit={submit}>
            <label>
              Email address
              <input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </label>
            {register && (
              <label>
                Contact phone
                <input
                  type="tel"
                  autoComplete="tel"
                  required
                  pattern="[+]?[1-9][0-9]{9,14}"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+919876543210"
                />
              </label>
            )}
            <label>
              Password
              <input
                type="password"
                autoComplete={register ? "new-password" : "current-password"}
                minLength={register ? 10 : 1}
                maxLength={128}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={
                  register ? "At least 10 characters" : "Your password"
                }
              />
            </label>
            {error && (
              <p role="alert" className="form-error">
                {error}
              </p>
            )}
            <button className="primary-button" disabled={busy || signingOut}>
              {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
              <ArrowRight size={18} />
            </button>
          </form>
          <p className="auth-alternate">
            {register ? "Already have an account?" : "New to EMPOWER?"}{" "}
            <Link to={register ? "/login" : "/register"}>
              {register ? "Sign in" : "Create an account"}
            </Link>
          </p>
          {!register &&
            (import.meta.env.DEV || import.meta.env.MODE === "e2e") &&
            import.meta.env.VITE_ENABLE_DEMO_LOGIN === "true" && (
              <section className="demo-helper">
                <strong className="text-indigo-700 text-sm">
                  Recruiter / Portfolio Quick Demo
                </strong>
                <p>Shared sandbox · Use synthetic information only.</p>
                <div className="demo-grid">
                  {demos.map(([label, role]) => (
                    <button
                      key={role}
                      type="button"
                      disabled={busy || signingOut}
                      onClick={(e) => submit(e, role)}
                    >
                      {label}
                      <ArrowRight size={14} />
                    </button>
                  ))}
                </div>
                <button
                  type="button"
                  className="dev-admin"
                  disabled={busy || signingOut}
                  onClick={(e) => submit(e, "admin")}
                >
                  Local Dev Admin (Hidden in Production)
                </button>
              </section>
            )}
          <div className="auth-note">
            <ShieldCheck size={16} />
            Secure sign-in. Your identity stays yours.
          </div>
        </div>
      </main>
    </div>
  );
}
