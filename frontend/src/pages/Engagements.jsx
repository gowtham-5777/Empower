import Receipt from "./Receipt";
import { respond } from "../services/adminService";
function ResponseForm({ id }) {
  const [message, set] = useState(""),
    [sending, busy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    const statement = form.elements.statement.value.trim(),
      evidence_urls = form.elements.links.value.split(/\s+/).filter(Boolean);
    if (!statement && !evidence_urls.length)
      return set("Add a statement or an evidence link.");
    busy(true);
    try {
      await respond(id, { statement, evidence_urls });
      form.reset();
      set("Response submitted. Your counterpart has been notified.");
    } catch (error) {
      set(errorMessage(error));
    } finally {
      busy(false);
    }
  }
  return (
    <form onSubmit={submit} className="grid gap-3 my-4">
      <b>Submit Response / Evidence</b>
      <label>
        Your statement
        <textarea name="statement" maxLength={5000} />
      </label>
      <label>
        Evidence URLs · one per line
        <textarea name="links" placeholder="https://" />
      </label>
      <button disabled={sending}>Submit Response / Evidence</button>
      <p role="status">{message}</p>
    </form>
  );
}
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { agreements, milestone } from "../services/engagementService";
import { review } from "../services/reviewService";
import { audit, checkout, order, verify } from "../services/escrowService";
import { useAction } from "../services/useAction";
import { errorMessage } from "../services/api";
import { Modal, Results, Badge } from "../components/common/UI";
import { label } from "../components/common/Fields";
import MessageButton from "../components/MessageButton";

import { pluralize, formatINR as money, formatDate } from "../utils/format";
const Sandbox = () => (
  <span className="sandbox">SANDBOX / RAZORPAY TEST MODE</span>
);

function Ledger({ item }) {
  const [open, toggle] = useState(false);
  const q = useQuery({
    queryKey: ["market", "ledger", item.id, item.escrow.status],
    queryFn: () => audit(item.id),
    enabled: open,
  });
  return (
    <details onToggle={(ev) => toggle(ev.currentTarget.open)}>
      <summary>Escrow Ledger</summary>
      {open && (
        <>
          <Sandbox />
          {q.isPending && <p role="status">Loading ledger…</p>}
          {q.error && <p role="alert">{errorMessage(q.error)}</p>}
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Event</th>
                  <th>Account</th>
                  <th>Debit</th>
                  <th>Credit</th>
                </tr>
              </thead>
              <tbody>
                {q.data?.ledger_entries.map((r) => (
                  <tr key={r.id}>
                    <td>
                      {r.note}
                      <br />
                      <small>{formatDate(r.created_at)}</small>
                    </td>
                    <td>{label(r.account_bucket)}</td>
                    {["DEBIT", "CREDIT"].map((type) => (
                      <td key={type}>
                        {type === r.entry_type ? money(r.amount) : "—"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {q.data?.ledger_entries.length === 0 && <p>Awaiting funding</p>}
        </>
      )}
    </details>
  );
}

import Execution from "./Execution";
function Feedback({ kind, submit, busy, worker }) {
  const [scores, score] = useState({});
  const [rating, rate] = useState(0);
  const dispute = kind === "dispute";
  return (
    <form
      className="stack"
      onSubmit={(ev) => {
        ev.preventDefault();
        const f = Object.fromEntries(new FormData(ev.currentTarget));
        submit(
          dispute
            ? {
                ...f,
                evidence_urls: f.evidence_urls
                  .trim()
                  .split(/\s+/)
                  .filter(Boolean),
              }
            : { rating, comment: f.comment, behavioral_ratings: scores },
        );
      }}
    >
      {dispute ? (
        <>
          <p>Submitting freezes sandbox release pending review.</p>
          <label>
            Reason
            <input name="reason_category" required maxLength={80} />
          </label>
          <label>
            Description
            <textarea name="description" required maxLength={5000} />
          </label>
          <label>
            Evidence links (optional, one per line)
            <textarea name="evidence_urls" />
          </label>
        </>
      ) : (
        <>
          <strong>Overall rating</strong>
          <div className="row stars">
            {[1, 2, 3, 4, 5].map((n) => (
              <button
                type="button"
                key={n}
                aria-label={pluralize(n, "star")}
                aria-pressed={rating === n}
                onClick={() => rate(n)}
              >
                {n <= rating ? "★" : "☆"}
              </button>
            ))}
          </div>
          {(worker
            ? ["payment_promptness", "workplace_safety", "requirement_accuracy"]
            : ["punctuality", "work_quality", "conduct", "reliability"]
          ).map((key) => (
            <div key={key} className="row spread">
              <span>{label(key)}</span>
              <div className="row stars">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    type="button"
                    key={n}
                    aria-label={label(key) + " " + n}
                    aria-pressed={scores[key] === n}
                    onClick={() => score({ ...scores, [key]: n })}
                  >
                    {n <= scores[key] ? "★" : "☆"}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <label>
            Public feedback
            <textarea name="comment" required maxLength={2000} />
          </label>
        </>
      )}
      <button
        className="primary-button"
        disabled={busy || (!dispute && !rating)}
      >
        {dispute ? "Submit dispute" : "Publish review"}
      </button>
    </form>
  );
}

export default function Engagements({ role }) {
  const worker = role === "worker";
  const query = useQuery({
    queryKey: ["market", "agreements", role],
    queryFn: () => agreements(role),
    refetchInterval: 5000,
  });
  const rows = query.data ?? [];
  const [modal, show] = useState(null);
  const [dismissed, skip] = useState([]);
  const pending = rows.find((e) => e.can_review && !dismissed.includes(e.id));
  const current = modal ?? (pending ? { kind: "review", item: pending } : null);
  const { kind, item, session } = current ?? {};
  const action = useAction();
  const busy = action.isPending;
  function close() {
    if (busy) return;
    if (kind === "review") skip((old) => [...old, item.id]);
    show(null);
    action.reset();
  }
  function run(fn) {
    action.mutate(fn, { onSuccess: () => show(null) });
  }
  async function fund() {
    const o = await order(item.id);
    if (o.mode === "SANDBOX_SIMULATOR") {
      show({ kind: "simulator", item, session: o });
      return;
    }
    show({ kind: "processing", item });
    const payment = await checkout(o);
    if (payment) await verify(item.id, payment);
    show(null);
  }
  const error = action.error && (
    <p role="alert">
      {action.error.isAxiosError
        ? errorMessage(action.error)
        : action.error.message}
    </p>
  );
  return (
    <section className="stack">
      <h1>Work agreements</h1>
      {worker && (
        <div className="card row spread">
          <div className="stack">
            <Sandbox />
            <small>Released earnings</small>
            <h2>
              {money(
                rows.reduce(
                  (sum, e) => sum + Number(e.released_worker_amount),
                  0,
                ),
              )}
            </h2>
          </div>
          <button onClick={() => show({ kind: "withdraw" })}>
            Withdraw Earnings (Coming Soon)
          </button>
        </div>
      )}
      {!current && error}
      <Results query={query} empty="Accepted applications will appear here.">
        {rows.map((e) => {
          const t = e.contract_terms_json,
            s = e.escrow?.status;
          const step = (path, title) => (
            <button
              className="primary-button"
              disabled={busy}
              onClick={() => run(() => milestone(e.id, path))}
            >
              {title}
            </button>
          );
          return (
            <article key={e.id} className="card stack">
              <div className="row spread">
                <span className="eyebrow">Digital Work Agreement #{e.id}</span>
                <Badge>{label(e.status)}</Badge>
              </div>
              <h2>{e.job.title}</h2>
              <div className="row">
                {e.counterpart.name} · {e.job.location}
                <MessageButton item={e} role={role} />
              </div>
              <p>{t.description}</p>
              <p>
                {[
                  formatDate(t.start_date),
                  t.duration_text,
                  t.working_hours,
                  label(t.pay_frequency),
                ]
                  .filter(Boolean)
                  .join(" · ")}
              </p>
              <div className="row">
                {["worker", "employer"].map((r) => (
                  <span
                    key={r}
                    className={e[r + "_signed_at"] ? "score" : "reason"}
                  >
                    {label(r)}{" "}
                    {e[r + "_signed_at"] ? "signed" : "signature pending"}
                  </span>
                ))}
              </div>
              <div className="stack payment">
                <div className="row spread">
                  <Sandbox />
                  <strong>{s ? label(s) : "Unfunded"}</strong>
                </div>
                <div className="amounts">
                  {[
                    ["Agreed pay", e.agreed_amount],
                    [
                      "Fee (" + Number(e.platform_fee_pct) + "%)",
                      e.platform_fee_amount,
                    ],
                    ["Worker payout", e.net_worker_amount],
                  ].map(([name, value]) => (
                    <div key={name}>
                      <small>{name}</small>
                      <h3>{money(value)}</h3>
                    </div>
                  ))}
                </div>
                <div className="row">
                  {e.status === "PENDING_SIGNATURE" &&
                    !e[role + "_signed_at"] &&
                    step("sign", "Sign Work Agreement")}
                  {!worker &&
                    e.status === "ACTIVE" &&
                    (!s || s === "INITIATED") && (
                      <button
                        disabled={busy}
                        className="primary-button"
                        onClick={() => show({ kind: "fund", item: e })}
                      >
                        Fund Escrow (Razorpay Test Mode)
                      </button>
                    )}

                  {worker &&
                    s === "WORK_STARTED" &&
                    step("request-completion", "Mark Completed")}
                  {!worker &&
                    s === "COMPLETION_REQUESTED" &&
                    step(
                      "confirm-completion",
                      "Confirm & Release Sandbox Escrow",
                    )}
                  {[
                    "FUNDS_HELD",
                    "WORK_STARTED",
                    "COMPLETION_REQUESTED",
                  ].includes(s) && (
                    <button
                      disabled={busy}
                      onClick={() => show({ kind: "dispute", item: e })}
                    >
                      Raise Dispute
                    </button>
                  )}
                  {s === "DISPUTED" && (
                    <p>Release frozen pending dispute review.</p>
                  )}
                </div>
                <Execution e={e} worker={worker} action={action} />
                {e.status === "DISPUTED" && e.dispute_id && (
                  <ResponseForm id={e.dispute_id} />
                )}
                {((e.worker_signed_at && e.employer_signed_at) ||
                  ["ACTIVE", "COMPLETED"].includes(e.status)) && (
                  <Receipt item={e} />
                )}
                {s && <Ledger item={e} />}
              </div>
              {e.can_review && (
                <button onClick={() => show({ kind: "review", item: e })}>
                  Write review
                </button>
              )}
              {e.reviews.map((r) => (
                <p key={r.reviewer_id}>
                  <strong>
                    {r.reviewer_id === e[role + "_id"]
                      ? "You"
                      : e.counterpart.name}{" "}
                    · {"★".repeat(r.rating)}
                  </strong>{" "}
                  {r.comment}
                </p>
              ))}
            </article>
          );
        })}
      </Results>
      {current && kind !== "processing" && (
        <Modal
          title={
            {
              fund: "Sandbox workflow notice",
              withdraw: "Sandbox workflow notice",
              simulator: "Sandbox Checkout",
              review: "Review your experience",
              dispute: "Raise Dispute",
            }[kind]
          }
          key={kind + item?.id}
          close={close}
        >
          <div className="stack">
            <Sandbox />
            {item && (
              <strong>
                {item.job.title} · {item.counterpart.name}
              </strong>
            )}
            {["fund", "withdraw"].includes(kind) && (
              <>
                <p>
                  Real-money payments and bank settlements are not live yet.
                  This Razorpay Test Mode workflow previews escrow protection.
                </p>
                <p>
                  Live bank payouts are not active yet and will be enabled once
                  real payment onboarding is completed.
                </p>
                {kind === "fund" && (
                  <button
                    className="primary-button"
                    disabled={busy}
                    onClick={() => action.mutate(fund)}
                  >
                    Continue to Test Checkout
                  </button>
                )}
              </>
            )}
            {kind === "simulator" && (
              <>
                <p>{session.legal_notice}</p>
                <p>
                  Fee {money(session.fee_amount)} · Worker receives{" "}
                  {money(session.net_worker_amount)}
                </p>
                <button
                  className="primary-button"
                  disabled={busy}
                  onClick={() =>
                    run(() =>
                      verify(item.id, {
                        razorpay_order_id: session.order_id,
                        razorpay_payment_id: "pay_sandbox_" + item.id,
                      }),
                    )
                  }
                >
                  Simulate payment of {money(session.gross_amount)}
                </button>
              </>
            )}
            {["review", "dispute"].includes(kind) && (
              <Feedback
                worker={worker}
                kind={kind}
                busy={busy}
                submit={(data) =>
                  run(() =>
                    kind === "review"
                      ? review(item.id, data)
                      : milestone(item.id, "dispute", data),
                  )
                }
              />
            )}
            {error}
          </div>
        </Modal>
      )}
      {kind === "processing" && error}
    </section>
  );
}
