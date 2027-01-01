import { ProofError } from "../services/prepareProof";
import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, UploadCloud } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, errorMessage } from "../services/api";
import {
  history,
  submit,
  useReadiness,
  updateWorker,
} from "../services/verificationService";
import { Modal, Badge } from "../components/common/UI";
import { useReferences } from "../services/referenceService";
import "./verification.css";

const names = {
  PAN: "PAN Card",
  DRIVING_LICENSE: "Driving License",
  PASSPORT: "Passport",
  AADHAAR_OKYC: "Aadhaar Offline e-KYC",
  VOTER_ID: "Voter ID",
  STUDENT_ID: "Student ID",
  GSTIN: "GSTIN",
  TRADE_LICENSE: "Trade License",
};
const verdict = {
  AUTO_VERIFIED: "Auto-Verified",
  MANUAL_REVIEW: "Pending Admin Review",
  AUTO_REJECTED: "Action Required",
};
const pillars = {
  format: ["Format & checksum", 30],
  registry: ["Registry & expiry", 30],
  image: ["Image quality", 20],
  selfie: ["Selfie & alignment", 20],
};
const items = {
  full_name: "Full name",
  phone: "Phone",
  city_locality: "City and locality",
  preferred_categories: "Preferred categories",
  skills: "Skills",
  expected_wage: "Expected wage",
  verified_identity: "Verified identity",
};
function usePreview(file) {
  const [src, set] = useState();
  useEffect(() => {
    if (!file) {
      set(null);
      return;
    }
    const url = URL.createObjectURL(file);
    set(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return src;
}
function Proof({ url, title }) {
  const [open, set] = useState(false);
  const q = useQuery({
    queryKey: ["proof", url],
    enabled: open,
    gcTime: 0,
    retry: false,
    queryFn: async () =>
      (await api.get(url.slice(4), { responseType: "blob" })).data,
  });
  const src = usePreview(open ? q.data : null);
  return (
    <>
      <button type="button" onClick={() => set(true)}>
        {title}
      </button>
      {open && (
        <Modal title={title} close={() => set(false)}>
          {q.error ? (
            <p role="alert">Proof unavailable.</p>
          ) : !src ? (
            "Loading…"
          ) : q.data.type === "application/pdf" ? (
            <iframe title={title} src={src} className="proof-frame" />
          ) : (
            <img className="proof-image" src={src} alt={title} />
          )}
        </Modal>
      )}
    </>
  );
}
export function Analysis({ doc, admin = false }) {
  const report = doc.analysis_report_json;
  return (
    <div className="proof-report">
      {report && (
        <>
          <div className="row spread">
            <strong>Confidence {doc.auto_score}/100</strong>
            <Badge>
              {doc.auto_verdict === "MANUAL_REVIEW" && doc.status !== "PENDING"
                ? "Reviewed by admin"
                : verdict[doc.auto_verdict]}
            </Badge>
          </div>
          <div className="proof-track">
            <div style={{ width: doc.auto_score + "%" }} />
          </div>
          <details open={!admin}>
            <summary>Automated Analysis Breakdown</summary>
            {Object.entries(pillars).map(([k, [label, max]]) => {
              const value = report.pillars[k];
              return (
                <div className="row spread" key={k}>
                  <span>{label}</span>
                  <strong
                    className={value === max ? "ok" : value ? "warn" : "fail"}
                  >
                    {value === max ? "Pass" : value ? "Warn" : "Fail"} · {value}
                    /{max}
                  </strong>
                </div>
              );
            })}
            {report.quality?.width && (
              <small>
                {report.quality.width} × {report.quality.height} · Brightness{" "}
                {report.quality.brightness} · Sharpness{" "}
                {report.quality.sharpness}
              </small>
            )}
            {report.risk_flags.map((flag, i) => (
              <p key={flag}>
                {admin && flag + " · "}
                {report.reasons[i]}
              </p>
            ))}
          </details>
        </>
      )}
      <div className="row">
        {doc.document_url && (
          <Proof title="View Uploaded Proof" url={doc.document_url} />
        )}
        {doc.selfie_url && <Proof title="View Selfie" url={doc.selfie_url} />}
      </div>
    </div>
  );
}
function Upload({ selfie = false }) {
  const [file, set] = useState();
  const src = usePreview(file);
  return (
    <label
      className="proof-drop"
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault();
        const files = event.dataTransfer.files;
        if (files.length !== 1) return;
        event.currentTarget.control.files = files;
        set(files[0]);
      }}
    >
      <UploadCloud />
      {selfie ? "Selfie (optional)" : "Document proof"}
      <input
        type="file"
        name={selfie ? "selfie_file" : "document_file"}
        required={!selfie}
        accept={
          "image/jpeg,image/webp,image/png" + (selfie ? "" : ",application/pdf")
        }
        onChange={(e) => set(e.target.files[0])}
      />
      {src && file?.type.startsWith("image/") && (
        <img src={src} alt="Local preview" />
      )}
    </label>
  );
}
function FixProfile({ profile, close }) {
  const [city, setCity] = useState(profile.city_id);
  const { cities, localities, categories } = useReferences(city);
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: updateWorker,
    onSuccess: () => {
      client.invalidateQueries();
      close();
    },
  });
  return (
    <Modal title="Complete worker profile" close={close}>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          save.mutate({
            ...Object.fromEntries(f),
            skills: f
              .get("skills")
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
            primary_category_ids: f.getAll("primary_category_ids").map(Number),
          });
        }}
      >
        <label>
          Full name
          <input required name="full_name" defaultValue={profile.full_name} />
        </label>
        <label>
          Skills, comma separated
          <input
            required
            name="skills"
            defaultValue={profile.skills?.join(", ")}
          />
        </label>
        <label>
          Expected wage
          <input
            type="number"
            required
            min=".01"
            step=".01"
            name="expected_wage"
            defaultValue={profile.expected_wage}
          />
        </label>
        {[
          [cities, "city_id"],
          [localities, "locality_id"],
          [categories, "primary_category_ids"],
        ].map(
          ([q, k]) =>
            q.data && (
              <label key={k}>
                {k === "city_id"
                  ? "City"
                  : k === "locality_id"
                    ? "Locality"
                    : "Preferred categories"}
                <select
                  required
                  name={k}
                  multiple={k === "primary_category_ids"}
                  defaultValue={profile[k]}
                  onChange={(e) => k === "city_id" && setCity(e.target.value)}
                >
                  {q.data.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name}
                    </option>
                  ))}
                </select>
              </label>
            ),
        )}
        <p>Saving requires identity verification again.</p>
        {save.error && <p role="alert">{errorMessage(save.error)}</p>}
        <button className="primary-button" disabled={save.isPending}>
          Save profile
        </button>
      </form>
    </Modal>
  );
}
export function Readiness({ compact = false }) {
  const { data: r, error } = useReadiness();
  const [editing, set] = useState(false);
  const profile = useQuery({
    queryKey: ["workerProfile"],
    enabled: editing,
    queryFn: async () => (await api.get("/profiles/worker")).data,
  });
  if (!r) return <p>{error ? errorMessage(error) : "Checking readiness…"}</p>;
  return (
    <section className="card stack">
      <div className="row spread">
        <h2>Profile readiness · {r.completion_pct}%</h2>
        {compact && (
          <Link to="/worker/verification">Verification Center →</Link>
        )}
      </div>
      <div className="proof-track">
        <div style={{ width: r.completion_pct + "%" }} />
      </div>
      {!compact && (
        <div className="proof-grid">
          {Object.entries(r.checklist).map(([k, done]) =>
            done ? (
              <span key={k} className="ok">
                ✓ {items[k]}
              </span>
            ) : k === "verified_identity" ? (
              <a key={k} href="#upload">
                Verify identity →
              </a>
            ) : (
              <button key={k} onClick={() => set(true)}>
                Add {items[k]} →
              </button>
            ),
          )}
        </div>
      )}
      {editing && profile.data && (
        <FixProfile profile={profile.data} close={() => set(false)} />
      )}
      {editing && profile.error && (
        <p role="alert">{errorMessage(profile.error)}</p>
      )}
    </section>
  );
}
export function Eligibility({ job, children }) {
  const { data: r, error } = useReadiness();
  if (!r) return <p>{error ? errorMessage(error) : "Checking eligibility…"}</p>;
  const license =
    job.requires_license &&
    (!r.has_valid_driving_license || r.driving_license_expiry < job.start_date);
  if (r.can_apply && !license) return children;
  return (
    <aside className="proof-alert stack">
      <strong>Before you apply</strong>
      {!!r.missing.length && (
        <p>Missing {r.missing.map((k) => items[k]).join(", ")}.</p>
      )}
      {license && (
        <p>
          Active, unexpired Driving License required through {job.start_date}.
        </p>
      )}
      <Link to="/worker/verification">Go to Verification Center →</Link>
    </aside>
  );
}
export default function Verification({ role }) {
  const profile = useAuth().user[role + "_profile"];
  const worker = role === "worker",
    org = profile.employer_type === "ORGANIZATION";
  const options = org
    ? ["GSTIN", "TRADE_LICENSE"]
    : [
        "PAN",
        "DRIVING_LICENSE",
        "VOTER_ID",
        ...(worker ? ["PASSPORT", "AADHAAR_OKYC", "STUDENT_ID"] : []),
      ];
  const [type, set] = useState(options[0]);
  const client = useQueryClient();
  const docs = useQuery({ queryKey: ["verification"], queryFn: history });
  const save = useMutation({
    mutationFn: submit,
    onSettled: () => client.invalidateQueries(),
  });
  const rows =
    docs.data?.filter((d) => d.target_profile_type === role.toUpperCase()) ||
    [];
  return (
    <div className="stack proof-center">
      <div>
        <span className="eyebrow">
          {org ? "Organization" : worker ? "Worker" : "Individual employer"} ·
          Sandbox
        </span>
        <h1>Verification Center</h1>
      </div>
      {worker ? (
        <Readiness />
      ) : (
        <section className="card">
          <Badge>{profile.verification_status}</Badge>{" "}
          {org
            ? "Verify your business for bulk campaigns or more than five openings."
            : "Confirm your identity with a personal document."}
        </section>
      )}
      <form
        className="card stack"
        id="upload"
        autoComplete="off"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget,
            data = new FormData(form);
          for (const [k, v] of [...data])
            if (!v || (v instanceof File && !v.name)) data.delete(k);
          data.set("target_profile_type", role.toUpperCase());
          form.elements.document_number.value = "";
          save.mutate(data);
        }}
      >
        <div className="row">
          <ShieldCheck />
          <h2>Submit proof</h2>
        </div>
        <p>
          Use synthetic documents only. Sandbox checks simulate registry and
          selfie alignment without biometric matching. Raw Aadhaar numbers are
          never stored. Aadhaar files are discarded after analysis.
        </p>
        <div className="proof-grid">
          <label>
            Document type
            <select
              name="doc_type"
              value={type}
              onChange={(e) => set(e.target.value)}
            >
              {options.map((k) => (
                <option key={k} value={k}>
                  {names[k]}
                </option>
              ))}
            </select>
          </label>
          <label>
            Document number
            <input name="document_number" required maxLength={100} key={type} />
          </label>
          <label>
            {org ? "Business name" : "Holder name"}
            <input
              name="holder_name"
              maxLength={160}
              required
              defaultValue={
                profile.full_name ||
                profile.business_name ||
                profile.display_name
              }
            />
          </label>
          {!org && (
            <label>
              Date of birth
              <input type="date" name="holder_dob" />
            </label>
          )}
          {["DRIVING_LICENSE", "PASSPORT"].includes(type) && (
            <label>
              Expiry date
              <input type="date" required name="expiry_date" />
            </label>
          )}
          {type === "DRIVING_LICENSE" && (
            <label>
              License class
              <select name="license_class">
                {[
                  "LMV",
                  "MCWG",
                  "MCWOG",
                  "TRANS",
                  "HMV",
                  "HGMV",
                  "HPMV",
                  "MGV",
                  "MPV",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
          )}
        </div>
        <small>
          JPEG, PNG or WebP · minimum 320 × 200 · PDF accepted for manual review
          · 3.5 MB total including selfie. Images over 1 MB are compressed
          automatically. PDFs are uploaded unchanged.
        </small>
        <div className="proof-grid" key={type}>
          <Upload />
          <Upload selfie />
        </div>
        {save.error && (
          <p role="alert">
            {save.error instanceof ProofError
              ? save.error.message
              : errorMessage(save.error)}
          </p>
        )}
        <button className="primary-button" disabled={save.isPending}>
          {save.isPending ? "Checking…" : "Submit for verification"}
        </button>
        {save.data && (
          <p role="status">
            {verdict[save.data.auto_verdict]} · {save.data.auto_score}/100
          </p>
        )}
      </form>
      <h2>Proof history</h2>
      {docs.error ? (
        <p role="alert">{errorMessage(docs.error)}</p>
      ) : (
        !rows.length && (
          <p>{docs.isPending ? "Loading…" : "No submissions yet."}</p>
        )
      )}
      {rows.map((d) => (
        <article className="card stack" key={d.id}>
          <div className="row spread">
            <strong>
              {names[d.doc_type] || d.doc_type} · {d.document_number_masked}
            </strong>
            <Badge>{d.status}</Badge>
          </div>
          <small>
            Submitted {new Date(d.created_at).toLocaleDateString()}
            {d.expiry_date && " · Expires " + d.expiry_date}
          </small>
          <Analysis doc={d} />
          {d.reviewer_notes &&
            !d.analysis_report_json?.reasons.includes(d.reviewer_notes) && (
              <p>{d.reviewer_notes}</p>
            )}
        </article>
      ))}
    </div>
  );
}
