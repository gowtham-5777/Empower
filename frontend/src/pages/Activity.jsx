import { useState } from "react";
import { Link } from "react-router-dom";
import {
  keepPreviousData,
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";
import {
  decide,
  getPlatformActivity,
  exportActivityCsv,
  getUserInspector,
} from "../services/adminService";
import { Results, Pagination } from "../components/common/UI";
import { formatEnumLabel as label, formatDate } from "../utils/format";
import Console from "./Admin";
import { Analysis } from "./Verification";

function Tabs({ names, index, set }) {
  return (
    <div className="op-filters">
      {names.map((name, i) => (
        <button key={name} aria-pressed={index === i} onClick={() => set(i)}>
          {name}
        </button>
      ))}
    </div>
  );
}
export function Audit() {
  const [index, set] = useState(0);
  return (
    <>
      <Tabs
        names={["Platform Activity Stream", "Admin Governance Log"]}
        index={index}
        set={set}
      />
      {index ? <Console section="audit-logs" /> : <Stream />}
    </>
  );
}

function Facts({ data }) {
  return (
    <dl>
      {Object.entries(data || {})
        .filter(([, v]) => v != null)
        .map(([k, v]) => (
          <div key={k}>
            <dt>{label(k)}</dt>
            <dd>
              {typeof v === "object" ? (
                Array.isArray(v) &&
                v.every((item) => typeof item !== "object") ? (
                  v.join(", ")
                ) : (
                  <Facts data={v} />
                )
              ) : (
                String(v)
              )}
            </dd>
          </div>
        ))}
    </dl>
  );
}
function ago(iso) {
  let mins = Math.floor((Date.now() - Date.parse(iso)) / 60000);
  return mins < 1
    ? "Just now"
    : mins < 60
      ? mins + " min ago"
      : mins < 1440
        ? Math.floor(mins / 60) + " hr ago"
        : Math.floor(mins / 1440) + " d ago";
}
const categories = {
  AUTH: "Auth",
  KYC: "KYC",
  JOB: "Jobs",
  APPLICATION: "Applications",
  ENGAGEMENT: "Engagements",
  ESCROW: "Escrow",
  ATTENDANCE: "Attendance",
  "SAFETY,DISPUTE": "Safety & Disputes",
  CHAT: "Chat",
  REVIEW: "Reviews",
  ADMIN: "Admin",
  SYSTEM: "System",
};
function Stream({ userId }) {
  const [params, set] = useState({ user_id: userId, page: 1 });
  const query = useQuery({
    queryKey: ["admin", "activity", params],
    placeholderData: keepPreviousData,
    queryFn: () => getPlatformActivity(params),
  });
  const download = useMutation({ mutationFn: exportActivityCsv });
  function filter(key) {
    return (e) =>
      set({ ...params, [key]: e.target.value || undefined, page: 1 });
  }
  return (
    <>
      <div className="op-filters">
        <input
          type="search"
          aria-label="Search activity"
          placeholder="Email, user ID, action, summary"
          onChange={filter("q")}
        />
        <select aria-label="Category" onChange={filter("category")}>
          <option value="">All categories</option>
          {Object.entries(categories).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        {["from", "to"].map((k) => (
          <label key={k}>
            {label(k)} (UTC){" "}
            <input type="date" onChange={filter("date_" + k)} />
          </label>
        ))}
        <button
          disabled={download.isPending}
          onClick={() => download.mutate(params)}
        >
          Export CSV
        </button>
      </div>
      {download.isError && <p role="alert">Export failed. Please retry.</p>}
      <Results query={query} empty="No matching activity.">
        <article className="activity">
          <table>
            <thead>
              <tr>
                {["Time", "Actor", "Activity", "Target", "IP address"].map(
                  (s) => (
                    <th key={s}>{s}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {query.data?.items.map((r) => (
                <tr key={r.id}>
                  <td>
                    <time title={new Date(r.created_at).toLocaleString()}>
                      {ago(r.created_at)}
                    </time>
                  </td>
                  <td>
                    {r.actor_user_id ? (
                      <Link to={"/admin/users/" + r.actor_user_id}>
                        {r.actor_email}
                        <br />
                        <span className="badge">User #{r.actor_user_id}</span>
                      </Link>
                    ) : (
                      r.actor_email
                    )}
                    <span className="badge">
                      {r.actor_role_context || "Account"}
                    </span>
                  </td>
                  <td>
                    <span className="badge">{r.event_category}</span>{" "}
                    <b>{label(r.event_type)}</b>
                    <p>{r.summary}</p>
                    <details>
                      <summary>Details</summary>
                      <Facts
                        data={{
                          event: r.id,
                          time: new Date(r.created_at).toLocaleString(),
                          user_agent: r.user_agent,
                          ...r.metadata_json,
                        }}
                      />
                    </details>
                  </td>
                  <td>
                    {r.entity_type
                      ? label(r.entity_type) + " #" + r.entity_id
                      : "—"}
                  </td>
                  <td>{r.ip_address || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </article>
      </Results>
      {query.data && (
        <Pagination
          {...query.data}
          change={(page) => set({ ...params, page })}
        />
      )}
    </>
  );
}

function Profile({ data, role }) {
  if (!data) return null;
  const { behavioral_summary_json: scores, ...facts } = data;
  const dimensions =
    role === "Worker"
      ? ["punctuality", "work_quality", "conduct", "reliability"]
      : ["payment_promptness", "workplace_safety", "requirement_accuracy"];
  return (
    <article>
      <h2>{role} profile</h2>
      <Facts data={facts} />
      <h3>Behavioral scorecard</h3>
      {dimensions.map((key) => (
        <label key={key}>
          {label(key)} · {scores?.[key] ?? "Unrated"}
          <progress max="5" value={scores?.[key] || 0} />
        </label>
      ))}
    </article>
  );
}
export function Inspector({ userId, current }) {
  const [index, set] = useState(0);
  const client = useQueryClient();
  const query = useQuery({
    queryKey: ["admin", "inspector", userId],
    queryFn: () => getUserInspector(userId),
  });
  const mutation = useMutation({
    mutationFn: decide,
    onSuccess: () => client.invalidateQueries({ queryKey: ["admin"] }),
  });
  const d = query.data,
    a = d?.account;
  const action = a?.is_active ? "Suspend" : "Reactivate";
  function change() {
    const reason = window.prompt(
      action + " account · Enter a reason for the governance log",
    );
    if (reason?.trim())
      mutation.mutate({
        path: "users/" + userId + "/status",
        body: { reason, is_active: !a.is_active },
      });
  }
  return (
    <Results query={query}>
      {a && (
        <>
          <article>
            <div className="row spread">
              <h2 style={{ textTransform: "none" }}>{a.email}</h2>
              {current !== a.id && (
                <button disabled={mutation.isPending} onClick={change}>
                  {action}
                </button>
              )}
            </div>
            <span className="badge">User #{a.id}</span>{" "}
            <span className="badge">
              {a.is_active ? "Active" : "Suspended"}
            </span>
            {[d.worker_profile, d.employer_profile].map(
              (p, i) =>
                p && (
                  <span key={i} className="badge">
                    {i ? "Employer" : "Worker"} ·{" "}
                    {p.trust_tier && label(p.trust_tier) + " · "}
                    {label(p.verification_status)}
                  </span>
                ),
            )}
            <p>
              {a.phone} · Joined {formatDate(a.created_at)} ·{" "}
              {a.is_admin ? "Administrator" : "Member"} · Token version{" "}
              {a.token_version}
            </p>
            {mutation.isError && (
              <p role="alert">Could not update this account.</p>
            )}
          </article>
          <Tabs
            names={[
              "Overview & Profiles",
              "KYC Proofs",
              "Marketplace & Escrow",
              "User Activity Timeline",
            ]}
            index={index}
            set={set}
          />
          {index === 0 && (
            <>
              <div className="op-grid">
                <Profile data={d.worker_profile} role="Worker" />
                <Profile data={d.employer_profile} role="Employer" />
              </div>
              <article>
                <h2>Operations</h2>
                <Facts data={d.counts} />
              </article>
            </>
          )}
          {index === 1 &&
            (d.verification_documents.length ? (
              d.verification_documents.map((doc) => (
                <article key={doc.id}>
                  <h2>
                    {label(doc.doc_type)} · {doc.document_number_masked}
                  </h2>
                  {label(doc.status)} · {doc.reviewer_notes}
                  <Analysis doc={doc} admin />
                  {!doc.preview_available && <p>Preview unavailable</p>}
                </article>
              ))
            ) : (
              <p>No proofs submitted.</p>
            ))}
          {index === 2 && (
            <>
              <article>
                <h2>Sandbox escrow</h2>
                <Facts data={d.escrow} />
              </article>
              <div className="op-grid">
                {Object.entries(d.recent).map(([key, rows]) => (
                  <article key={key}>
                    <h2>
                      {label(key)} · {d.counts[key]}
                    </h2>
                    {rows.map((row) => (
                      <Facts key={row.id} data={row} />
                    ))}
                  </article>
                ))}
              </div>
            </>
          )}
          {index === 3 && <Stream userId={userId} />}
        </>
      )}
    </Results>
  );
}
