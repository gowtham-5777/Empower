import { useState } from "react";
import { useLocation } from "react-router-dom";
import { WorkspaceFrame } from "../layouts/WorkspaceFrame";
import { useAuth } from "../context/AuthContext";
import { api, errorMessage } from "../services/api";

export default function Security() {
  const { user } = useAuth();
  const source = useLocation().state?.mode;
  const mode =
    user.is_admin && (!source || source === "admin")
      ? "admin"
      : source === "employer" || (!source && user.employer_profile)
        ? "employer"
        : "worker";
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [done, setDone] = useState(false);
  async function change(event) {
    event.preventDefault();
    const form = event.currentTarget;
    setBusy(true);
    setError("");
    setDone(false);
    try {
      await api.post(
        "/auth/change-password",
        Object.fromEntries(new FormData(form)),
      );
      form.reset();
      setDone(true);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <WorkspaceFrame mode={mode} sections={mode === "admin" ? {} : undefined}>
      <form className="card stack" style={{ maxWidth: 520 }} onSubmit={change}>
        <a href={"/" + mode + "/dashboard"}>← Back to dashboard</a>
        <h1>Account security</h1>
        <p>
          Use at least 10 characters with letters and numbers. Changing your
          password signs you out of other browsers.
        </p>
        <label>
          Current password
          <input
            required
            type="password"
            name="current_password"
            autoComplete="current-password"
            maxLength={128}
          />
        </label>
        <label>
          New password
          <input
            required
            type="password"
            name="new_password"
            autoComplete="new-password"
            minLength={10}
            maxLength={128}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        {done && (
          <p role="status">Password changed. Other sessions have ended.</p>
        )}
        <button className="primary-button" disabled={busy}>
          Change password
        </button>
      </form>
    </WorkspaceFrame>
  );
}
