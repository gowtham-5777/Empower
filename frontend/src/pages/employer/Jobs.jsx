import SummaryStrip from "../../components/SummaryStrip";
import { pluralize } from "../../utils/format";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../context/AuthContext";
import { jobs, transition } from "../../services/jobService";
import { errorMessage } from "../../services/api";
import { useAction } from "../../services/useAction";
import { Badge, Results } from "../../components/common/UI";
import { label, pay } from "../../components/common/Fields";

const statuses = ["DRAFT", "OPEN", "FILLED", "CLOSED", "CANCELLED", "EXPIRED"];
export default function Jobs({ dashboard = false }) {
  const profile = useAuth().user.employer_profile;
  const [status, set] = useState("");
  const query = useQuery({
    queryKey: ["market", "own", status],
    queryFn: () => jobs("/my", { status: status || undefined }),
  });
  const action = useAction();
  const list = query.data ?? [];
  const metrics = {
    "Active jobs": list.filter((j) => j.status === "OPEN").length,
    "Total applicants": list.reduce((n, j) => n + j.applicant_count, 0),
    "Vacancies filled": list.reduce((n, j) => n + j.vacancies_filled, 0),
  };
  return (
    <div className="stack">
      <div className="row spread">
        <div>
          <Badge>{label(profile.employer_type)} employer</Badge>
          <h1>
            {dashboard
              ? profile.business_name || profile.display_name
              : "Manage jobs"}
          </h1>
        </div>
        <Link className="primary-button" to="/employer/jobs/new">
          + Post a job
        </Link>
      </div>
      {dashboard && query.data && (
        <>
          <Link to="/employer/verification">Verification Center →</Link>
          <SummaryStrip role="employer" active={metrics["Active jobs"]} />
          <small>
            {metrics["Total applicants"]} applicants ·{" "}
            {metrics["Vacancies filled"]} vacancies filled
          </small>
          <div className="row spread">
            <h2>Recent postings</h2>
            <Link to="/employer/jobs">Manage all →</Link>
          </div>
        </>
      )}
      {!dashboard && (
        <div className="row">
          {["", ...statuses].map((s) => (
            <button key={s} aria-pressed={s === status} onClick={() => set(s)}>
              {label(s || "All")}
            </button>
          ))}
        </div>
      )}
      {action.error && <p role="alert">{errorMessage(action.error)}</p>}
      <Results query={query} empty="No postings here yet.">
        {list.slice(0, dashboard ? 3 : undefined).map((j) => {
          const path = "/employer/jobs/" + j.id;
          const editable =
            ["DRAFT", "OPEN"].includes(j.status) && !j.vacancies_filled;
          const button = (name) => (
            <button
              disabled={action.isPending}
              onClick={() => action.mutate(() => transition(j.id, name))}
            >
              {label(name)}
            </button>
          );
          return (
            <article className="card stack" key={j.id}>
              <div className="row spread">
                <h2>{j.title}</h2>
                <Badge>{label(j.status)}</Badge>
              </div>
              <p>
                {pay(j)} · {j.duration_text}{" "}
                {j.is_bulk_campaign && " · Bulk campaign"}
              </p>
              <div className="row">
                <div
                  role="progressbar"
                  aria-label="Vacancies filled"
                  aria-valuenow={j.vacancies_filled}
                  aria-valuemin={0}
                  aria-valuemax={j.vacancies}
                  className="h-2 w-full overflow-hidden rounded-full bg-slate-200"
                >
                  <div
                    className={
                      j.vacancies_filled === j.vacancies
                        ? "h-full bg-emerald-500"
                        : "h-full bg-amber-500"
                    }
                    style={{
                      width: (100 * j.vacancies_filled) / j.vacancies + "%",
                    }}
                  />
                </div>
                {j.vacancies_filled} / {j.vacancies} filled
              </div>
              <div className="row">
                <Link className="primary-button" to={path + "/applicants"}>
                  {pluralize(j.applicant_count, "applicant")} →
                </Link>
                {!dashboard && (
                  <>
                    {editable && <Link to={path + "/edit"}>Edit</Link>}
                    {j.status === "DRAFT" && button("publish")}
                    {j.status === "OPEN" && button("close")}
                    {editable && button("cancel")}
                  </>
                )}
              </div>
            </article>
          );
        })}
      </Results>
    </div>
  );
}
