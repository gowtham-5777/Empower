import { Link } from "react-router-dom";
import { pluralize, formatDate } from "../../utils/format";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { MapPin, CalendarDays } from "lucide-react";
import { jobs } from "../../services/jobService";
import { apply } from "../../services/applicationService";
import { errorMessage } from "../../services/api";
import { useAction } from "../../services/useAction";
import { useAuth } from "../../context/AuthContext";
import { Badge, Results, Modal, Pagination } from "../../components/common/UI";
import { Fields, Select, pay, label } from "../../components/common/Fields";
import Match from "../../components/common/Match";
import { Eligibility } from "../Verification";

function Detail({ job, close }) {
  const [note, setNote] = useState("");
  const action = useAction();
  const { user } = useAuth();
  return (
    <Modal title={job.title} close={close}>
      <div className="stack">
        <strong>{pay(job)}</strong>
        <p>
          {job.locality}, {job.city} · {formatDate(job.start_date)} ·{" "}
          {job.duration_text} · {job.working_hours}
        </p>
        <p>{job.description}</p>
        <div className="row">
          {job.required_skills.map((s, i) => (
            <Badge key={i}>{s}</Badge>
          ))}
        </div>
        <Match item={job} />
        {job.is_sample_listing ? (
          <aside className="card stack">
            <b className="pilot">Pilot sample</b>
            <p>
              This is a curated pilot showcase listing. Switch to Employer mode
              to post a live job and test the full hiring & escrow workflow.
            </p>
            <Link className="primary-button" to="/employer/dashboard">
              Switch to Employer mode
            </Link>
          </aside>
        ) : user.id === job.employer_id ? (
          <p>You posted this job.</p>
        ) : action.isSuccess ? (
          <p role="status">Application sent. Track it in Applications.</p>
        ) : (
          <Eligibility job={job}>
            <label>
              Cover note (optional)
              <textarea
                maxLength={2000}
                rows={3}
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </label>
            {action.error && <p role="alert">{errorMessage(action.error)}</p>}
            <button
              className="primary-button"
              disabled={action.isPending}
              onClick={() => action.mutate(() => apply(job.id, note))}
            >
              Apply
            </button>
          </Eligibility>
        )}
      </div>
    </Modal>
  );
}

export default function Jobs({ top = false }) {
  const [form, set] = useState({}),
    [params, search] = useState({ page: 1, limit: top ? 3 : 6 }),
    [detail, open] = useState();
  const query = useQuery({
    queryKey: ["market", "jobs", top, params],
    placeholderData: keepPreviousData,
    queryFn: () => jobs(top ? "/recommended" : "", params),
  });
  const update = (patch) => set({ ...form, ...patch });
  return (
    <div className="stack">
      {!top && (
        <>
          <h1>Find jobs</h1>
          <form
            className="card filters"
            onSubmit={(e) => {
              e.preventDefault();
              search({
                ...Object.fromEntries(
                  Object.entries(form).filter(([, v]) => v !== ""),
                ),
                page: 1,
                limit: 6,
              });
            }}
          >
            <label className="wide">
              Search jobs
              <input
                type="search"
                placeholder="Title, description or skill"
                value={form.q ?? ""}
                onChange={(e) => update({ q: e.target.value })}
              />
            </label>
            <Fields form={form} update={update} />
            {["min_pay", "max_pay"].map((k) => (
              <label key={k}>
                {label(k)} (₹)
                <input
                  type="number"
                  min="0"
                  step=".01"
                  value={form[k] ?? ""}
                  onChange={(e) => update({ [k]: e.target.value })}
                />
              </label>
            ))}
            <Select
              title="Hiring"
              value={form.is_bulk_campaign}
              options={[
                { id: "true", name: "Bulk campaigns" },
                { id: "false", name: "Standard jobs" },
              ]}
              change={(v) => update({ is_bulk_campaign: v })}
            />
            <Select
              title="Sort by"
              value={form.sort_by ?? "newest"}
              options={["newest", "highest_pay", "best_match"]}
              change={(v) => update({ sort_by: v })}
            />
            <div className="row">
              <button className="primary-button">Search</button>
              <button
                type="button"
                onClick={() => {
                  set({});
                  search({ page: 1, limit: 6 });
                }}
              >
                Reset
              </button>
            </div>
          </form>
          {query.data && <h2>{pluralize(query.data.total, "open job")}</h2>}
        </>
      )}
      <Results
        query={query}
        empty="No matching jobs. Try another city or a wider pay range."
      >
        {query.data?.items.map((j) => (
          <article className="card stack" key={j.id}>
            <div className="row spread">
              <span className="eyebrow">{j.category}</span>
              <Badge>
                {j.is_bulk_campaign ? "Bulk · " : ""}
                {j.vacancies - j.vacancies_filled} open
              </Badge>
            </div>
            <div className="row spread">
              {j.is_sample_listing && <b className="pilot">Pilot sample</b>}
              <h2>{j.title}</h2>
              <strong>{pay(j)}</strong>
            </div>
            <div className="row muted">
              <MapPin size={16} />
              {j.locality}, {j.city}
              <CalendarDays size={16} />
              {j.duration_text} · {label(j.employment_type)}
            </div>
            <Match item={j} />
            <div>
              <button onClick={() => open(j)}>View job →</button>
            </div>
          </article>
        ))}
        {!top && query.data && (
          <Pagination
            {...query.data}
            change={(page) => search({ ...params, page })}
          />
        )}
      </Results>
      {detail && <Detail job={detail} close={() => open(null)} />}
    </div>
  );
}
