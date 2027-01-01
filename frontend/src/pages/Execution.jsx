import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, errorMessage } from "../services/api";
import { milestone } from "../services/engagementService";
import { Modal } from "../components/common/UI";
import { formatEnumLabel as label, formatINR as money } from "../utils/format";

const titles = {
  "report-no-show": "Report No-Show",
  cancel: "Cancel Engagement",
  "pro-rata-settle": "Pro-Rata Early Settlement",
  "safety-report": "Urgent Safety Report",
};
function Countdown({ until }) {
  const [now, set] = useState(Date.now);
  useEffect(() => {
    const t = setInterval(() => set(Date.now()), 30000);
    return () => clearInterval(t);
  }, []);
  const minutes = Math.max(
    0,
    Math.ceil(
      (Date.parse(until + (/[Z+]|-\d\d:\d\d$/.test(until) ? "" : "Z")) - now) /
        60000,
    ),
  );
  return (
    <strong className="score">
      48-hour auto-release protection ·{" "}
      {minutes
        ? Math.floor(minutes / 60) + "h " + (minutes % 60) + "m left"
        : "Due at next sweep"}
    </strong>
  );
}

export default function Execution({ e, worker, action }) {
  const [dialog, set] = useState(""),
    [pin, enter] = useState(""),
    [copy, copied] = useState("Copy PIN");
  const s = e.escrow?.status,
    held = s === "FUNDS_HELD",
    started = s === "WORK_STARTED",
    requested = s === "COMPLETION_REQUESTED",
    multi = e.planned_days > 1 && (started || requested);
  const base = "/engagements/" + e.id + "/",
    priced = ["cancel", "pro-rata-settle"].includes(dialog);
  const days = useQuery({
    queryKey: ["market", "days", e.id],
    queryFn: () => api.get(base + "attendance").then((r) => r.data),
    enabled: multi,
    refetchInterval: 10000,
  });
  const quote = useQuery({
    queryKey: ["market", "preview", e.id, dialog, e.verified_days, s],
    queryFn: () =>
      api
        .get(base + "settlement-preview", { params: { action: dialog } })
        .then((r) => r.data),
    enabled: priced,
    refetchInterval: 15000,
    retry: false,
  });
  const q = quote.data,
    busy = action.isPending;
  const send = (path, data) =>
    action.mutate(() => milestone(e.id, path, data), {
      onSuccess: () => set(""),
    });
  const ask = (key) => (
    <button
      disabled={busy}
      className={key === "safety-report" ? "text-red-800 border-red-300" : ""}
      onClick={() => {
        action.reset();
        set(key);
      }}
    >
      {titles[key]}
    </button>
  );
  return (
    <>
      {held &&
        (worker ? (
          <form
            className="row"
            onSubmit={(ev) => {
              ev.preventDefault();
              send("verify-arrival", { otp_code: pin });
            }}
          >
            <label>
              4-digit arrival PIN
              <input
                required
                inputMode="numeric"
                pattern="[0-9]{4}"
                maxLength={4}
                value={pin}
                onChange={(ev) => enter(ev.target.value)}
              />
            </label>
            <button className="primary-button" disabled={busy}>
              Verify On-Site Arrival
            </button>
          </form>
        ) : (
          <div className="card stack">
            <strong>4-Digit Arrival OTP PIN</strong>
            <div className="row">
              <output className="text-3xl font-bold tracking-widest">
                {e.start_otp_code}
              </output>
              <button
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(e.start_otp_code);
                    copied("Copied");
                  } catch {
                    copied("Select PIN to copy");
                  }
                }}
              >
                {copy}
              </button>
            </div>
            Share this PIN with your worker when they arrive on site
          </div>
        ))}
      {requested && e.auto_release_at && (
        <Countdown until={e.auto_release_at} />
      )}
      {multi && (
        <div className="card stack">
          <strong>
            Daily attendance · {e.verified_days} / {e.planned_days} verified
          </strong>
          {days.error && <p role="alert">{errorMessage(days.error)}</p>}
          {days.data?.logs.map((l) => (
            <div className="row spread" key={l.id}>
              {l.work_date} · {label(l.status)}
              {!worker && l.status === "LOGGED" && (
                <button
                  disabled={busy}
                  onClick={() => send("attendance/" + l.id + "/verify")}
                >
                  Verify attendance
                </button>
              )}
            </div>
          ))}
          {worker && started && (
            <form
              className="row"
              onSubmit={(ev) => {
                ev.preventDefault();
                send("attendance/check-in", {
                  work_date: ev.target.day.value || null,
                });
              }}
            >
              <label>
                Work date (defaults to today)
                <input type="date" name="day" />
              </label>
              <button disabled={busy}>Log Daily Attendance</button>
            </form>
          )}
          {!worker &&
            e.verified_days > 0 &&
            e.verified_days < e.planned_days &&
            ask("pro-rata-settle")}
        </div>
      )}
      <div className="row">
        {!worker && held && ask("report-no-show")}
        {!worker &&
          (e.status === "PENDING_SIGNATURE" ||
            (e.status === "ACTIVE" && (!s || s === "INITIATED" || held))) &&
          ask("cancel")}
        {["ACTIVE", "COMPLETION_REQUESTED"].includes(e.status) &&
          ask("safety-report")}
        {e.safety_flagged && (
          <strong className="text-red-800">Urgent Safety</strong>
        )}
        {e.cancellation_policy_applied && label(e.cancellation_policy_applied)}
      </div>
      {dialog && (
        <Modal title={titles[dialog]} close={() => !busy && set("")}>
          <form
            className="stack"
            onSubmit={(ev) => {
              ev.preventDefault();
              send(
                dialog +
                  (dialog === "pro-rata-settle"
                    ? "?verified_days=" + e.verified_days
                    : priced
                      ? "?policy=" + q.policy
                      : ""),
                dialog === "safety-report"
                  ? { description: ev.target.description.value }
                  : undefined,
              );
            }}
          >
            {priced ? (
              quote.error ? (
                <p role="alert">{errorMessage(quote.error)}</p>
              ) : q ? (
                <>
                  <strong>{label(q.policy)} · Sandbox</strong>
                  <p>Employer refund {money(q.employer_refund)}</p>
                  <p>
                    Worker {dialog === "cancel" ? "compensation" : "payout"}{" "}
                    {money(q.worker_payout)}
                  </p>
                  <p>Platform fee {money(q.platform_fee)}</p>
                </>
              ) : (
                <p>Calculating…</p>
              )
            ) : dialog === "safety-report" ? (
              <label>
                Describe the incident. This freezes the agreement and alerts
                administrators.
                <textarea name="description" required maxLength={5000} />
              </label>
            ) : (
              <p>
                Confirm the worker did not arrive. This refunds all held funds,
                records a no-show and releases the seat.
              </p>
            )}
            {action.error && <p role="alert">{errorMessage(action.error)}</p>}
            <button
              className="primary-button"
              disabled={
                busy || (priced && (!q || quote.isFetching || quote.isError))
              }
            >
              Confirm {titles[dialog]}
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}
