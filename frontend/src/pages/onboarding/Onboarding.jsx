import { useState } from "react";
import {
  Navigate,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Building2, House, UploadCloud } from "lucide-react";
import { errorMessage } from "../../services/api";
import { onboard, me } from "../../services/authService";
import { useReferences } from "../../services/referenceService";
import { useAuth } from "../../context/AuthContext";
import { WorkspaceFrame } from "../../layouts/WorkspaceFrame";

const workerProofs = [
  "DRIVING_LICENSE",
  "PAN",
  "VOTER_ID",
  "STUDENT_ID",
  "TRADE_CERT",
];
const personalProofs = ["PAN", "VOTER_ID", "DRIVING_LICENSE"];
const businessProofs = ["GSTIN", "SHOP_EST_LICENSE", "TRADE_CERT"];
import { formatEnumLabel as labelFor } from "../../utils/format";

export default function Onboarding() {
  const { mode } = useParams(),
    { user } = useAuth(),
    client = useQueryClient(),
    navigate = useNavigate();
  const worker = mode === "worker";
  const [params] = useSearchParams();
  const organizationStart = !worker && params.get("tier") === "organization";
  const [tier, setTier] = useState(
      organizationStart ? "ORGANIZATION" : "INDIVIDUAL",
    ),
    [city, setCity] = useState(""),
    [locality, setLocality] = useState("");
  const [selected, setSelected] = useState([]),
    [search, setSearch] = useState(""),
    [docType, setDocType] = useState(
      worker ? "DRIVING_LICENSE" : organizationStart ? "GSTIN" : "PAN",
    );
  const [file, setFile] = useState(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const { cities, localities, categories } = useReferences(city);
  if (!["worker", "employer"].includes(mode))
    return <Navigate to="/worker" replace />;
  if (user[mode + "_profile"]?.onboarding_completed)
    return <Navigate to={"/" + mode} replace />;
  const organization = !worker && tier === "ORGANIZATION";
  const proofs = worker
    ? workerProofs
    : organization
      ? businessProofs
      : personalProofs;
  const referenceError = cities.error || localities.error || categories.error;
  function changeTier(value) {
    setTier(value);
    setDocType(value === "ORGANIZATION" ? "GSTIN" : "PAN");
    setFile(null);
  }
  async function submit(event) {
    event.preventDefault();
    setError("");
    if (worker && !selected.length) {
      setError("Choose at least one job category.");
      return;
    }
    if (!file) {
      setError("Upload your verification proof.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Your proof must be at most 5 MB.");
      return;
    }
    const fields = new FormData(event.currentTarget),
      value = (key) => fields.get(key)?.toString().trim() || "";
    const payload = {
      city_id: Number(city),
      locality_id: Number(locality),
      bio: value("bio"),
      proof: {
        doc_type: docType,
        doc_number_masked: "****" + value("last_four"),
      },
    };
    if (worker)
      Object.assign(payload, {
        full_name: value("full_name"),
        primary_category_ids: selected,
        skills: value("skills")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        experience_years: Number(value("experience_years")),
        expected_wage: value("expected_wage"),
        wage_unit: value("wage_unit"),
        availability_status: value("availability_status"),
        languages: value("languages")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
    else
      Object.assign(payload, {
        employer_type: tier,
        display_name: value("display_name"),
        ...(organization
          ? {
              business_name: value("business_name"),
              industry: value("industry"),
              business_reg_number: value("business_reg_number"),
            }
          : {}),
      });
    const body = new FormData();
    body.append("data", JSON.stringify(payload));
    body.append("proof_file", file);
    setBusy(true);
    try {
      await onboard(mode, body);
      const { data } = await me();
      client.setQueryData(["me"], data);
      navigate("/" + mode, { replace: true });
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <WorkspaceFrame mode={mode}>
      <div className="onboarding-heading">
        <span className="eyebrow">LET'S GET YOU STARTED</span>
        <h1>
          {worker ? "Make your skills count." : "Find your kind of help."}
        </h1>
        <p className="lead">
          {worker
            ? "Tell us about your work and where you want to grow."
            : "Choose how you hire. We’ll tailor your workspace to you."}
        </p>
      </div>
      {!worker && (
        <div className="tier-grid" role="group" aria-label="Employer type">
          <button
            type="button"
            className={"tier-card " + (tier === "INDIVIDUAL" ? "selected" : "")}
            aria-pressed={tier === "INDIVIDUAL"}
            onClick={() => changeTier("INDIVIDUAL")}
          >
            <House />
            <strong>Individual / Household Employer</strong>
            <span>Help for your home, shop, or occasional task.</span>
          </button>
          <button
            type="button"
            className={"tier-card " + (organization ? "selected" : "")}
            aria-pressed={organization}
            onClick={() => changeTier("ORGANIZATION")}
          >
            <Building2 />
            <strong>Organization / Bulk Hiring Employer</strong>
            <span>Build teams for your business and larger projects.</span>
          </button>
        </div>
      )}
      <form onSubmit={submit} className="onboarding-form">
        <section className="form-section">
          <div className="section-heading">
            <span>01</span>
            <div>
              <h2>
                {worker
                  ? "Your profile"
                  : organization
                    ? "Your organization"
                    : "About you"}
              </h2>
              <p>A few details to make this workspace yours.</p>
            </div>
          </div>
          <div className="form-grid">
            <label>
              {worker
                ? "Full name"
                : organization
                  ? "Authorized contact person"
                  : "Full name"}
              <input
                name={worker ? "full_name" : "display_name"}
                required
                maxLength={120}
                autoComplete="name"
                placeholder="Your full name"
              />
            </label>
            {!worker && (
              <label>
                Contact phone
                <input value={user.phone} readOnly />
                <small>Saved with your unified account.</small>
              </label>
            )}
            {organization && (
              <>
                <label>
                  Organization legal / trade name
                  <input name="business_name" required maxLength={120} />
                </label>
                <label>
                  Industry sector
                  <input
                    name="industry"
                    required
                    maxLength={120}
                    placeholder="e.g. Logistics, construction"
                  />
                </label>
                <label>
                  Business registration number
                  <input
                    name="business_reg_number"
                    minLength={3}
                    maxLength={80}
                    required
                  />
                </label>
              </>
            )}
            <label>
              {organization ? "Office city" : "City"}
              <select
                required
                value={city}
                onChange={(e) => {
                  setCity(e.target.value);
                  setLocality("");
                }}
                disabled={cities.isPending}
              >
                <option value="">Choose a city</option>
                {cities.data?.map((c) => (
                  <option value={c.id} key={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {organization ? "Office locality" : "Locality"}
              <select
                required
                value={locality}
                onChange={(e) => setLocality(e.target.value)}
                disabled={!city || localities.isFetching}
              >
                <option value="">Choose a locality</option>
                {localities.data?.map((l) => (
                  <option value={l.id} key={l.id}>
                    {l.name} · {l.pincode}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </section>
        {worker && (
          <section className="form-section">
            <div className="section-heading">
              <span>02</span>
              <div>
                <h2>What you bring</h2>
                <p>Your strengths, experience, and preferences.</p>
              </div>
            </div>
            <div className="category-field">
              <span className="field-label">Job categories</span>
              <details className="category-dropdown">
                <summary>
                  {selected.length
                    ? selected.length + " categories selected"
                    : "Choose your categories"}
                </summary>
                <input
                  aria-label="Search job categories"
                  placeholder="Search 20 categories + custom tasks"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
                <div className="category-options">
                  {categories.data
                    ?.filter((c) =>
                      c.name.toLowerCase().includes(search.toLowerCase()),
                    )
                    .map((c) => (
                      <label key={c.id}>
                        <input
                          type="checkbox"
                          checked={selected.includes(c.id)}
                          onChange={(e) =>
                            setSelected(
                              e.target.checked
                                ? [...selected, c.id]
                                : selected.filter((id) => id !== c.id),
                            )
                          }
                        />
                        <span>{c.name}</span>
                      </label>
                    ))}
                </div>
              </details>
              <div className="selected-chips">
                {categories.data
                  ?.filter((c) => selected.includes(c.id))
                  .map((c) => (
                    <span key={c.id}>{c.name}</span>
                  ))}
              </div>
            </div>
            <div className="form-grid">
              <label>
                Skills, separated by commas
                <input
                  name="skills"
                  required
                  maxLength={1000}
                  placeholder="Driving, route planning"
                />
              </label>
              <label>
                Years of experience
                <input
                  type="number"
                  name="experience_years"
                  min="0"
                  max="70"
                  defaultValue="0"
                  required
                />
              </label>
              <label>
                Expected wage (₹)
                <input
                  type="number"
                  name="expected_wage"
                  min="0.01"
                  max="9999999999"
                  step="0.01"
                  required
                />
              </label>
              <label>
                Wage frequency
                <select name="wage_unit" defaultValue="DAILY">
                  {["HOURLY", "DAILY", "WEEKLY", "MONTHLY", "FIXED"].map(
                    (v) => (
                      <option key={v}>{v}</option>
                    ),
                  )}
                </select>
              </label>
              <label>
                Availability
                <select name="availability_status">
                  {["AVAILABLE", "BUSY", "UNAVAILABLE"].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
              <label>
                Languages, separated by commas
                <input
                  name="languages"
                  placeholder="Telugu, Hindi, English"
                  maxLength={500}
                />
              </label>
            </div>
          </section>
        )}
        <section className="form-section">
          <div className="section-heading">
            <span>{worker ? "03" : "02"}</span>
            <div>
              <h2>
                {organization
                  ? "Business verification"
                  : "Identity verification"}
              </h2>
              <p>
                {organization
                  ? "Upload your business registration proof."
                  : "Use a valid non-Aadhaar identity document."}
              </p>
            </div>
          </div>
          <div className="privacy-note">
            Please do not upload Aadhaar. Only enter the last four characters of
            your chosen document number.
          </div>
          <div className="form-grid">
            <label>
              Proof type
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
              >
                {proofs.map((v) => (
                  <option value={v} key={v}>
                    {v === "TRADE_CERT" && organization
                      ? "Trade license / certificate"
                      : labelFor(v)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Last four characters
              <input
                name="last_four"
                key={tier}
                pattern="[A-Za-z0-9]{4}"
                minLength={4}
                maxLength={4}
                required
                autoComplete="off"
                placeholder="e.g. 1234"
              />
            </label>
          </div>
          <label className="upload-box">
            <UploadCloud size={28} />
            <strong>{file ? file.name : "Choose synthetic proof only"}</strong>
            <span>PDF, PNG or JPEG · maximum 5 MB</span>
            <input
              key={tier}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg"
              required
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>
          <label>
            About{" "}
            {worker
              ? "you"
              : organization
                ? "your organization"
                : "your hiring needs"}{" "}
            (optional)
            <textarea name="bio" rows="3" maxLength={2000} />
          </label>
        </section>
        {(error || referenceError) && (
          <p className="form-error" role="alert">
            {error || errorMessage(referenceError)}
          </p>
        )}
        <div className="form-footer">
          <p>
            Your other workspace stays separate.
            <br />
            You can set it up whenever you're ready.
          </p>
          <button
            className="primary-button"
            disabled={busy || !!referenceError || cities.isPending}
          >
            {busy ? "Saving profile…" : "Open my workspace"}
            <ArrowRight size={18} />
          </button>
        </div>
      </form>
    </WorkspaceFrame>
  );
}
