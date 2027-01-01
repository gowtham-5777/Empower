import { Analysis } from "./Verification";
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  keepPreviousData,
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import { readAdmin, decide } from "../services/adminService";
import { api, errorMessage } from "../services/api";
import { Modal, Results, Pagination } from "../components/common/UI";

import {
  formatEnumLabel as label,
  formatDate as date,
  formatINR as money,
} from "../utils/format";
const hints = {
  total: "All registered accounts",
  active: "Accounts allowed to sign in",
  suspended: "Accounts blocked from signing in",
  workers_onboarded: "Completed worker profiles",
  individual_employers: "Personal hiring profiles",
  organization_employers: "Business hiring profiles",
  open_jobs: "Postings accepting applications",
  filled_jobs: "Postings with all seats taken",
  total_applications: "Submissions across all job statuses",
  active_engagements: "Agreements currently active",
  completed_engagements: "Agreements marked complete",
  held: "Test funds awaiting settlement",
  released: "Net test payouts to workers",
  refunded: "Test funds returned to employers",
  fees: "Platform fees from test settlements",
};
function auditLabel(r) {
  const d = r.details_json;
  switch (r.action) {
    case "VERIFICATION_REVIEW":
      return d.decision === "APPROVE"
        ? "Approved Verification"
        : "Rejected Verification";
    case "DISPUTE_RESOLVED":
      return (
        "Resolved Dispute (" +
        label(d.resolution_type).replace("Custom ", "") +
        ")"
      );
    case "USER_STATUS":
      return d.is_active ? "Reactivated User" : "Suspended User";
    case "JOB_MODERATED":
      return d.action === "CLOSE" ? "Closed Job" : "Cancelled Job";
    default:
      return label(r.action);
  }
}
const statuses = {
  verifications: ["PENDING", "APPROVED", "REJECTED"],
  disputes: ["OPEN", "UNDER_REVIEW", "RESOLVED"],
  users: ["active", "suspended"],
  jobs: ["DRAFT", "OPEN", "FILLED", "CLOSED", "CANCELLED", "EXPIRED"],
};
function Reference({ url }) {
  return /^https?:\/\//i.test(url) ? (
    <a href={url} target="_blank" rel="noreferrer">
      {url}
    </a>
  ) : (
    <code>{url}</code>
  );
}
function Facts({ data, currency = false, kpi = false }) {
  return (
    <dl>
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{label(k)}</dt>
          <dd>
            {currency || k.startsWith("compensation_")
              ? money(v)
              : Array.isArray(v)
                ? v.join(", ")
                : k === "start_date"
                  ? date(v)
                  : ["employment_type", "pay_frequency"].includes(k)
                    ? label(v)
                    : typeof v === "boolean"
                      ? v
                        ? "Yes"
                        : "No"
                      : String(v ?? "—")}
          </dd>
          {kpi && <dd className="hint">{hints[k]}</dd>}
        </div>
      ))}
    </dl>
  );
}
function Maintenance() {
  const client = useQueryClient();
  const urgent = useQuery({
    queryKey: ["admin", "urgent"],
    queryFn: () => readAdmin("disputes", { status: "OPEN", limit: 10 }),
    refetchInterval: 15000,
  });
  const sweep = useMutation({
    mutationFn: () => api.post("/admin/lifecycle-sweeps").then((r) => r.data),
    onSuccess: () => client.invalidateQueries(),
  });
  return (
    <>
      {urgent.data?.items
        .filter((x) => x.is_safety_incident)
        .map((x) => (
          <Link
            key={x.id}
            className="block rounded-lg bg-red-800 text-white p-3"
            to="/admin/disputes"
          >
            Urgent Safety · {x.engagement.contract_terms_json.title}
          </Link>
        ))}
      <article className="card stack">
        <h3>Marketplace maintenance</h3>
        <p>
          Expire past jobs, reopen unsigned offers and release eligible sandbox
          funds.
        </p>
        <button disabled={sweep.isPending} onClick={() => sweep.mutate()}>
          Run Lifecycle Sweeps
        </button>
        {sweep.data && <Facts data={sweep.data} />}
        {sweep.error && <p role="alert">{errorMessage(sweep.error)}</p>}
      </article>
    </>
  );
}
function Dashboard({ data: d }) {
  return (
    <>
      <h2>Needs Attention</h2>
      <Maintenance />
      <div className="op-grid">
        {Object.entries(d.trust).map(([k, v]) => (
          <Link
            key={k}
            to={
              k === "open_disputes" ? "/admin/disputes" : "/admin/verifications"
            }
          >
            <strong>{v}</strong>{" "}
            {v === 1 ? label(k).replace(/s$/, "") : label(k)} →
            <p>
              {k === "open_disputes"
                ? "Inspect unresolved cases and evidence"
                : "Check pending identity and business documents"}
            </p>
          </Link>
        ))}
      </div>
      <article>
        <small>SANDBOX / TEST MODE</small>
        <h2>Sandbox Escrow Volume · Test Mode Only</h2>
        <Facts data={d.escrow} kpi currency />
        {d.legal_notice}
      </article>
      <div className="op-grid">
        {["users", "marketplace"].map((k) => (
          <article key={k}>
            <h2>{k}</h2>
            <Facts data={d[k]} kpi />
          </article>
        ))}
      </div>
      <article>
        <h2>Jobs by city</h2>
        <p>
          All postings, including drafts and closed jobs. Bars compare each city
          with the busiest city.
        </p>
        {d.cities.map((c) => (
          <div className="op-city" key={c.id}>
            {c.name}
            <progress
              aria-label={c.name + " jobs"}
              value={c.jobs}
              max={Math.max(1, ...d.cities.map((x) => x.jobs))}
            />
            {c.jobs}
          </div>
        ))}
      </article>
    </>
  );
}
function Resolution({ d, ask }) {
  const unfunded = !d.escrow || d.escrow.status === "INITIATED";
  const [mode, set] = useState(unfunded ? "FULL_REFUND" : "FULL_RELEASE"),
    [split, slide] = useState(50);
  const pct =
    mode === "FULL_RELEASE" ? 100 : mode === "FULL_REFUND" ? 0 : split;
  const paise = (n) => Math.round(Number(n) * 100);
  const share = (n) => Math.floor((paise(n) * pct + 50) / 100);
  const gross = unfunded ? 0 : d.escrow.gross_amount,
    fee = unfunded ? 0 : share(d.escrow.platform_fee_amount),
    award = share(gross);
  const amounts = {
    worker: (award - fee) / 100,
    employer_refund: (paise(gross) - award) / 100,
    platform_fee: fee / 100,
  };
  return (
    <article>
      <small>SANDBOX / TEST MODE</small>
      <h2>3. Choose a resolution</h2>
      <p>
        {
          {
            FULL_RELEASE:
              "Pay the worker the full agreed amount less the platform fee.",
            PARTIAL_SPLIT:
              "Set the worker share. The fee scales with the award and the employer receives the balance.",
            FULL_REFUND:
              "Return the entire amount to the employer. No fee or worker payout applies.",
          }[mode]
        }
      </p>
      <select
        disabled={unfunded}
        aria-label="Resolution"
        value={mode}
        onChange={(e) => set(e.target.value)}
      >
        {["FULL_RELEASE", "PARTIAL_SPLIT", "FULL_REFUND"].map((m) => (
          <option key={m} value={m}>
            {label(m)}
          </option>
        ))}
      </select>
      {mode === "PARTIAL_SPLIT" && (
        <label>
          Worker share before fee · {pct}%
          <input
            type="range"
            min="1"
            max="99"
            value={split}
            onChange={(e) => slide(+e.target.value)}
          />
        </label>
      )}
      <Facts data={amounts} currency />
      <button
        onClick={() =>
          ask({
            title: label(mode) + " · #" + d.id,
            path: "disputes/" + d.id + "/resolve",
            body: { resolution_type: mode, worker_payout_pct: pct },
            field: "admin_notes",
            amounts,
          })
        }
      >
        Review decision
      </button>
    </article>
  );
}
function Court({ rows, ask }) {
  const [id, pick] = useState(null),
    d = rows.find((r) => r.id === id) || rows[0];
  if (!d) return null;
  const s = d.escrow || {
    mode: "SANDBOX",
    status: "UNFUNDED",
    ledger_entries: [],
    gross_amount: 0,
    net_worker_amount: 0,
    platform_fee_amount: 0,
  };
  return (
    <div className="court">
      <div>
        {rows.map((x) => (
          <button key={x.id} aria-pressed={x === d} onClick={() => pick(x.id)}>
            {x.is_safety_incident && (
              <strong className="rounded bg-red-800 p-1 text-white">
                Urgent Safety
              </strong>
            )}{" "}
            #{x.id} · {label(x.status)}
            <br />
            {x.engagement.contract_terms_json.title}
          </button>
        ))}
      </div>
      <div>
        <article>
          <small>
            CASE #{d.id} / {label(d.status)}
          </small>
          <h2>
            1. Case summary ·{" "}
            {/^[A-Z_]+$/.test(d.reason_category)
              ? label(d.reason_category)
              : d.reason_category}
          </h2>
          <h3>Agreed contract terms</h3>
          <Facts data={d.engagement.contract_terms_json} />
        </article>
        <article>
          <h2>2. Statements and evidence</h2>
          {["worker", "employer"].map((role) => {
            const p = d[role],
              raised = p.user_id === d.raised_by_id;
            return (
              <section key={role}>
                <b>
                  {role} · {p.name} {raised ? "(filed)" : ""}
                </b>
                <p>
                  {p.city} · {label(p.verification_status)} · ★ {p.avg_rating} (
                  {p.total_reviews})
                </p>
                <p style={{ whiteSpace: "pre-wrap" }}>
                  {raised
                    ? d.description
                    : d.counter_statement || "No statement submitted"}
                </p>
                {(raised ? d.evidence_urls : d.counter_evidence_urls).map(
                  (url, i) => (
                    <div key={i}>
                      <Reference url={url} />
                    </div>
                  ),
                )}
              </section>
            );
          })}

          <h3>Job chat · read only</h3>
          {d.messages.length === 0
            ? "No messages"
            : d.messages.map((m) => (
                <p key={m.id}>
                  <b>
                    {m.sender_id === d.worker.user_id ? "Worker" : "Employer"}
                  </b>{" "}
                  · {date(m.created_at)}
                  <br />
                  {m.body}
                </p>
              ))}
        </article>
        <article>
          <small>
            {label(s.mode)} / {label(s.status)}
          </small>
          <Facts
            data={{
              gross: s.gross_amount,
              fee: s.platform_fee_amount,
              net: s.net_worker_amount,
            }}
            currency
          />
          {s.ledger_entries.map((l) => (
            <p key={l.id}>
              {date(l.created_at)} · {label(l.entry_type)} ·{" "}
              {label(l.account_bucket)} · {money(l.amount)}
            </p>
          ))}
          {s.legal_notice}
        </article>
        {d.status === "RESOLVED" ? (
          <article>
            <h2>
              {label(d.resolution_type)} · {d.worker_payout_pct}%
            </h2>
            {d.admin_notes}
          </article>
        ) : (
          <Resolution key={d.id} d={d} ask={ask} />
        )}
      </div>
    </div>
  );
}
function Directory({ kind, rows, ask, currentEmail }) {
  const headers = {
    users: ["Account", "Profiles", "Access"],
    jobs: ["Job", "Employer", "Status"],
    verifications: ["Applicant", "Document", "Review"],
    "audit-logs": ["Time / Admin", "Action / Target", "Details"],
  };
  return (
    <article>
      <table className={kind === "verifications" ? "verification" : ""}>
        <thead>
          <tr>
            {headers[kind].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const path = kind + "/" + r.id + "/";
            function action(
              title,
              suffix,
              body,
              field = "reason",
              optional = false,
            ) {
              return (
                <button
                  onClick={() =>
                    ask({
                      title: title + " · " + (r.title || r.name || r.email),
                      path: path + suffix,
                      body,
                      field,
                      optional,
                    })
                  }
                >
                  {title}
                </button>
              );
            }
            return (
              <tr key={r.id}>
                {kind === "users" ? (
                  <>
                    <td>
                      {r.email}
                      <br />
                      <Link className="inspect" to={"/admin/users/" + r.id}>
                        Inspect 360&deg;
                      </Link>
                      <br />{" "}
                      {r.is_admin && (
                        <span className="badge">Administrator</span>
                      )}
                    </td>
                    <td>
                      {r.worker && (
                        <span className="badge">Worker · {r.worker}</span>
                      )}
                      <br />
                      {r.employer && (
                        <span className="badge">
                          {label(r.employer_type)} · {r.employer}
                        </span>
                      )}
                    </td>
                    <td>
                      <span className="badge">
                        {r.is_active ? "Active" : "Suspended"}
                      </span>
                      <br />
                      {r.email !== currentEmail &&
                        action(
                          r.is_active ? "Suspend" : "Reactivate",
                          "status",
                          { is_active: !r.is_active },
                        )}
                    </td>
                  </>
                ) : kind === "jobs" ? (
                  <>
                    <td>
                      <b>{r.title}</b>
                      <p>{r.description}</p>
                    </td>
                    <td>
                      {r.email}
                      <br />
                      {r.city}
                    </td>
                    <td>
                      <span className="badge">{label(r.status)}</span>
                      <br />
                      {r.status !== "CANCELLED" && (
                        <>
                          {r.status !== "CLOSED" &&
                            action("Close", "moderate", { action: "CLOSE" })}
                          {action("Cancel", "moderate", { action: "CANCEL" })}
                        </>
                      )}
                    </td>
                  </>
                ) : kind === "verifications" ? (
                  <>
                    <td>
                      <b>{r.name}</b>
                      <br />
                      {r.email}
                      <br />
                      {r.city} ·{" "}
                      <span className="badge">
                        {label(r.applicant_role || r.profile_type)}
                      </span>
                      <Link
                        className="inspect"
                        to={"/admin/users/" + r.user_id}
                      >
                        Inspect 360&deg;
                      </Link>
                      <br />
                      <p>Submitted {date(r.created_at)}</p>
                    </td>
                    <td>
                      {label(r.doc_type)} · {r.doc_number_masked}
                      <br />
                      {r.holder_name_submitted && (
                        <p>
                          {r.holder_name_submitted} {r.holder_dob}
                        </p>
                      )}
                      {r.expiry_date && (
                        <p>
                          {r.license_class} · Expires {r.expiry_date}
                        </p>
                      )}
                      <Analysis doc={r} admin />
                    </td>
                    <td>
                      <span className="badge">{label(r.status)}</span>
                      <br />
                      {r.reviewer_notes}
                      {r.status === "PENDING" && (
                        <>
                          {action(
                            "Approve",
                            "review",
                            { decision: "APPROVE" },
                            "reviewer_notes",
                            true,
                          )}
                          {action(
                            "Reject",
                            "review",
                            { decision: "REJECT" },
                            "reviewer_notes",
                          )}
                        </>
                      )}
                    </td>
                  </>
                ) : (
                  <>
                    <td>
                      {date(r.created_at)}
                      <br />
                      {r.admin_email}
                    </td>
                    <td>
                      {auditLabel(r)}
                      <br />
                      {label(r.target_type)} #{r.target_id}
                    </td>
                    <td>
                      <details>
                        <summary>View details</summary>
                        <pre>
                          {JSON.stringify(
                            r.details_json,
                            (key, value) =>
                              /(_amount|_refund)$/.test(key)
                                ? money(value)
                                : typeof value === "string" &&
                                    /^[A-Z]+(_[A-Z]+)*$/.test(value)
                                  ? label(value)
                                  : value,
                            2,
                          )}
                        </pre>
                      </details>
                    </td>
                  </>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </article>
  );
}
export default function Console({ section }) {
  const mod = section === "moderation",
    client = useQueryClient();
  const [kind, tab] = useState(mod ? "users" : section),
    [filters, set] = useState(
      section === "verifications" ? { status: "PENDING" } : {},
    ),
    [page, go] = useState(1),
    [dialog, show] = useState(null),
    [notice, say] = useState("");
  const overview = useQuery({
    queryKey: ["admin", "overview"],
    queryFn: () => readAdmin("overview"),
    enabled: kind === "dashboard" || kind === "jobs",
  });
  const list = useQuery({
    queryKey: ["admin", kind, filters, page],
    placeholderData: (data, previous) =>
      previous?.queryKey[1] === kind ? keepPreviousData(data) : undefined,
    queryFn: () => readAdmin(kind, { ...filters, page }),
    enabled: kind !== "dashboard",
  });
  const mutation = useMutation({
    mutationFn: decide,
    onSuccess: () => {
      show(null);
      say("Decision recorded in the audit log.");
      client.invalidateQueries();
    },
  });
  const ask = (d) => {
    mutation.reset();
    say("");
    show(d);
  };
  function filter(key, value) {
    go(1);
    set({ ...filters, [key]: value || undefined });
  }
  function select(key, options) {
    return (
      <select
        aria-label={label(key)}
        value={filters[key] || ""}
        onChange={(e) => filter(key, e.target.value)}
      >
        <option value="">All · {label(key)}</option>
        {options.map((o) => (
          <option key={o.id ?? o} value={o.id ?? o}>
            {o.name ?? label(o)}
          </option>
        ))}
      </select>
    );
  }
  if (kind === "dashboard")
    return (
      <Results query={overview}>
        {overview.data && <Dashboard data={overview.data} />}
      </Results>
    );
  return (
    <>
      {mod &&
        ["users", "jobs"].map((t) => (
          <button
            key={t}
            aria-pressed={kind === t}
            onClick={() => {
              tab(t);
              set({});
              go(1);
            }}
          >
            {t}
          </button>
        ))}
      <div className="op-filters">
        {mod && (
          <input
            placeholder={"Search " + kind}
            value={filters.q || ""}
            onChange={(e) => filter("q", e.target.value)}
          />
        )}
        {kind === "verifications"
          ? statuses[kind].map((s) => (
              <button
                key={s}
                aria-pressed={filters.status === s}
                onClick={() => filter("status", s)}
              >
                {label(s)}
              </button>
            ))
          : statuses[kind] && select("status", statuses[kind])}
        {kind === "jobs" && select("city_id", overview.data?.cities || [])}
        {kind === "verifications" &&
          select("profile_type", ["WORKER", "EMPLOYER"])}
        {kind === "audit-logs" && (
          <>
            {select("action", [
              "VERIFICATION_REVIEW",
              "DISPUTE_RESOLVED",
              "USER_STATUS",
              "JOB_MODERATED",
            ])}
            {select("target_type", ["verification", "dispute", "user", "job"])}
          </>
        )}
      </div>
      <p role="status">
        {list.isPlaceholderData ? "Updating results..." : notice}
      </p>
      <div
        inert={list.isPlaceholderData ? "" : undefined}
        aria-hidden={list.isPlaceholderData || undefined}
      >
        <Results query={list}>
          {list.data &&
            (kind === "disputes" ? (
              <Court rows={list.data.items} ask={ask} />
            ) : (
              <Directory
                currentEmail={client.getQueryData(["me"])?.email}
                rows={list.data.items}
                kind={kind}
                ask={ask}
              />
            ))}
        </Results>
        {list.data && <Pagination {...list.data} change={go} />}
      </div>
      {dialog && (
        <Modal
          title={dialog.title}
          close={() => !mutation.isPending && show(null)}
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              mutation.mutate({
                path: dialog.path,
                body: {
                  ...dialog.body,
                  [dialog.field]: e.target.elements.notes.value.trim(),
                },
              });
            }}
          >
            {dialog.body.is_active === false && (
              <p role="alert">
                Suspending this user immediately revokes all active sessions and
                blocks sign-in.
              </p>
            )}
            {dialog.body.decision && (
              <p>
                Check the proof against the applicant details. Explain any
                rejection so the applicant can correct it.
              </p>
            )}
            {dialog.body.action && (
              <p>
                Explain why this job must be{" "}
                {dialog.body.action === "CLOSE"
                  ? "closed to new applications"
                  : "cancelled"}
                . The employer will receive this reason.
              </p>
            )}
            {dialog.amounts && (
              <>
                <p>Final sandbox settlement. This cannot be reversed.</p>
                <Facts data={dialog.amounts} currency />
              </>
            )}
            <label>
              {label(dialog.field)}{" "}
              {dialog.optional
                ? "(optional)"
                : dialog.amounts
                  ? "(at least 10 characters)"
                  : "(required)"}
              <textarea
                name="notes"
                required={!dialog.optional}
                minLength={dialog.amounts ? 10 : 1}
              />
            </label>
            {mutation.error && (
              <p role="alert">{errorMessage(mutation.error)}</p>
            )}
            <button disabled={mutation.isPending}>Confirm decision</button>
          </form>
        </Modal>
      )}
    </>
  );
}
