import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../context/AuthContext";
import { jobs, saveJob } from "../../services/jobService";
import { errorMessage } from "../../services/api";
import { useAction } from "../../services/useAction";
import { Badge, Results } from "../../components/common/UI";
import { Fields } from "../../components/common/Fields";

const initial = {
  title: "",
  description: "",
  category_id: "",
  city_id: "",
  locality_id: "",
  employment_type: "",
  pay_frequency: "",
  compensation_min: "",
  compensation_max: "",
  duration_text: "",
  start_date: "",
  working_hours: "",
  required_skills: [],
  vacancies: 1,
  is_bulk_campaign: false,
  status: "OPEN",
};
export default function JobForm() {
  const { id } = useParams();
  const query = useQuery({
    queryKey: ["market", "detail", id],
    queryFn: () => jobs("/" + id),
    enabled: !!id,
  });
  if (!id) return <Editor />;
  return (
    <Results query={query}>
      {query.data && <Editor key={id} job={query.data} />}
    </Results>
  );
}
function Editor({ job }) {
  const applications = useQuery({
    queryKey: ["market", "locks", job?.id],
    queryFn: () => jobs("/" + job.id + "/applications"),
    enabled: !!job,
  });
  const locked = applications.data?.some((a) =>
    ["APPLIED", "SHORTLISTED", "ACCEPTED"].includes(a.status),
  );
  const organization =
    useAuth().user.employer_profile.employer_type === "ORGANIZATION";
  const navigate = useNavigate();
  const action = useAction(() => navigate("/employer/jobs"));
  const [form, set] = useState(() =>
    job
      ? Object.fromEntries(Object.keys(initial).map((k) => [k, job[k]]))
      : initial,
  );
  const [skills, tag] = useState(form.required_skills.join(", "));
  const update = (patch) => set({ ...form, ...patch });
  const field = (key, title, type = "text", props = {}) => (
    <label>
      {title}
      <input
        required
        type={type}
        disabled={
          !!locked &&
          ["compensation_min", "compensation_max", "duration_text"].includes(
            key,
          )
        }
        {...props}
        value={form[key]}
        onChange={(e) => update({ [key]: e.target.value })}
      />
    </label>
  );
  const tags = [
    ...new Set(
      skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    ),
  ];
  function submit(e) {
    e.preventDefault();
    action.mutate(() =>
      saveJob(job?.id, {
        ...form,
        required_skills: tags,
        status: job?.status ?? e.nativeEvent.submitter?.value ?? "OPEN",
      }),
    );
  }
  return (
    <form className="stack" onSubmit={submit}>
      <h1>{job ? "Edit job" : "Post a job"}</h1>
      <section className="card stack">
        <h2>Role and location</h2>
        {locked && (
          <p className="rounded-lg bg-amber-100 p-3 text-amber-950">
            Workers have applied. Pay, location and duration are locked. You can
            still clarify the responsibilities.
          </p>
        )}
        {field("title", "Job title", "text", { maxLength: 160 })}
        <label>
          Responsibilities
          <textarea
            rows={4}
            required
            value={form.description}
            onChange={(e) => update({ description: e.target.value })}
          />
        </label>
        <div className="form-grid">
          <Fields locked={locked} required {...{ form, update }} />
        </div>
        <label>
          Required skills, separated by commas
          <input value={skills} onChange={(e) => tag(e.target.value)} />
        </label>
        <div className="row">
          {tags.map((s) => (
            <Badge key={s}>{s}</Badge>
          ))}
        </div>
      </section>
      <section className="card stack">
        <h2>Pay and schedule</h2>
        <div className="form-grid">
          {field("compensation_min", "Minimum pay (₹)", "number", {
            min: 0.01,
            step: 0.01,
          })}
          {field("compensation_max", "Maximum pay (₹)", "number", {
            min: form.compensation_min || 0.01,
            step: 0.01,
          })}
          {field("start_date", "Start date", "date")}
          {field("duration_text", "Duration", "text", {
            placeholder: "e.g. 3 months",
          })}
          {field("working_hours", "Working hours")}
        </div>
        <small>
          Acceptance locks the minimum pay per selected period into the
          agreement.
        </small>
      </section>
      <section className="card stack">
        <h2>Hiring capacity</h2>
        <label className="row">
          <input
            type="checkbox"
            disabled={!organization}
            checked={form.is_bulk_campaign}
            onChange={(e) => update({ is_bulk_campaign: e.target.checked })}
          />
          Bulk hiring campaign
        </label>
        {field("vacancies", "Vacancies", "number", {
          min: 1,
          max: organization ? undefined : 5,
        })}
        {!organization && (
          <p>
            Individual employers can hire up to five people. Upgrade to an
            organization profile for bulk campaigns or larger teams.
          </p>
        )}
      </section>
      {action.error && <p role="alert">{errorMessage(action.error)}</p>}
      <div className="row">
        <button
          disabled={action.isPending}
          className="primary-button"
          value="OPEN"
        >
          {job ? "Save changes" : "Publish Live Now"}
        </button>
        {!job && (
          <button disabled={action.isPending} value="DRAFT">
            Save as Draft
          </button>
        )}
      </div>
    </form>
  );
}
