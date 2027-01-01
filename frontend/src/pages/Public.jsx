import { PublicFooter, Pricing, Pillars } from "./TrustPages";
import BrandLogo from "../components/common/BrandLogo";
import { pluralize } from "../utils/format";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  ArrowUpRight,
  ArrowRight,
  MapPin,
  Briefcase,
  Building2,
  UserRound,
  ShieldCheck,
  Radio,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { jobs } from "../services/jobService";
import { Select, pay } from "../components/common/Fields";
import { Pagination, Results } from "../components/common/UI";
import Network from "./Network";
import "./public.css";

const tracks = [
  [
    UserRound,
    "Worker",
    "Share your skills, find nearby shifts and track your earnings.",
    "worker",
  ],
  [
    Briefcase,
    "Individual employer",
    "Find help for your household or small business.",
    "individual",
  ],
  [
    Building2,
    "Organization",
    "Post multiple openings and review applicants in batches.",
    "organization",
  ],
];

function Explorer({ home, cities, categories, city, choose }) {
  const [params] = useSearchParams();
  const [category, filter] = useState(params.get("category") || "");
  const [q, type] = useState("");
  const [page, turn] = useState(1);
  const { user } = useAuth();
  const filters = {
    city_id: city || undefined,
    category_id: category || undefined,
    q,
    page,
    limit: home ? 3 : 9,
  };
  const query = useQuery({
    queryKey: ["publicJobs", filters],
    placeholderData: keepPreviousData,
    queryFn: () => jobs("", filters),
  });
  return (
    <section id="explore">
      {home ? (
        <>
          <small>LOCAL OPPORTUNITIES</small>
          <h2>5-City Live Explorer</h2>
          <div className="metros">
            {cities.map((c) => (
              <button
                key={c.id}
                aria-pressed={city === c.id}
                onClick={() => choose(city === c.id ? 0 : c.id)}
              >
                {c.name} · {c.open_jobs}
                {c.sample_jobs > 0 && (
                  <span>{c.sample_jobs} pilot samples</span>
                )}
                <span>{c.top_categories[0]?.name || "No openings yet"}</span>
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          <small>PUBLIC MARKETPLACE</small>
          <h1>Browse jobs</h1>
          <div className="pubFilters">
            <label>
              Search jobs
              <input
                type="search"
                maxLength={160}
                placeholder="Job title or skill"
                value={q}
                onChange={(e) => {
                  type(e.target.value);
                  turn(1);
                }}
              />
            </label>
            <Select
              title="City"
              options={cities}
              value={city || ""}
              change={(v) => {
                choose(Number(v));
                turn(1);
              }}
            />
            <Select
              title="Category"
              options={categories}
              value={category}
              change={(v) => {
                filter(v);
                turn(1);
              }}
            />
            <button
              onClick={() => {
                choose(0);
                filter("");
                type("");
                turn(1);
              }}
            >
              Reset
            </button>
          </div>
          <p aria-live="polite">
            {pluralize(query.data?.total ?? "…", "open job")}
          </p>
        </>
      )}
      <Results
        query={query}
        empty="No openings match. Try a different category or city."
      >
        <div className="pubGrid">
          {query.data?.items.map((j) => (
            <article key={j.id}>
              <small>{j.category}</small>
              {j.is_sample_listing && <b className="pilot">Pilot sample</b>}
              <h3>{j.title}</h3>
              <span>
                <MapPin size={15} /> {j.locality}, {j.city}
              </span>
              <p>{j.description}</p>
              <strong>{pay(j)}</strong>
              <footer>
                {j.duration_text}{" "}
                {j.is_sample_listing ? (
                  <Link
                    to={
                      user
                        ? "/employer/dashboard"
                        : "/register?track=individual"
                    }
                  >
                    Post a live job
                  </Link>
                ) : (
                  <Link
                    to={
                      user?.worker_profile
                        ? "/worker/jobs"
                        : user
                          ? "/onboarding/worker"
                          : "/login"
                    }
                  >
                    {user ? "Apply" : "Sign in to apply"}{" "}
                    <ArrowUpRight size={16} />
                  </Link>
                )}
              </footer>
            </article>
          ))}
        </div>
      </Results>
      {home ? (
        <Link className="pubBtn" to={city ? "/jobs?city=" + city : "/jobs"}>
          View all jobs <ArrowRight size={17} />
        </Link>
      ) : (
        query.data && <Pagination {...query.data} change={turn} />
      )}
    </section>
  );
}

export default function Public({ home = false }) {
  const [params] = useSearchParams();
  const [city, choose] = useState(Number(params.get("city")) || 0);
  const { user } = useAuth();
  const overview = useQuery({
    queryKey: ["publicOverview"],
    staleTime: 0,
    refetchOnMount: "always",
    refetchOnWindowFocus: true,
    queryFn: async () => (await api.get("/public/overview")).data,
  });
  const categories = useQuery({
    queryKey: ["categories", undefined],
    queryFn: async () => (await api.get("/reference/categories")).data,
  });
  const stats = overview.data,
    cities = (stats?.cities || []).map((city) => ({
      ...city,
      sample_jobs:
        stats.listing_groups?.find(
          (group) => group.city_id === city.id && group.is_sample_listing,
        )?.open_jobs || 0,
    }));
  return (
    <>
      <main className="showcase">
        <nav className={home ? "" : "paperNav"}>
          <Link className="brand" to="/">
            <BrandLogo variant={home ? "dark" : "light"} />
          </Link>
          <Link to="/jobs">Browse jobs</Link>
          <Link className="pubBtn" to="/login">
            {user ? "Workspace" : "Sign in"} <ArrowUpRight size={16} />
          </Link>
        </nav>
        {overview.isError || categories.isError ? (
          <p role="alert">
            Marketplace unavailable.{" "}
            <button
              onClick={() => {
                overview.refetch();
                categories.refetch();
              }}
            >
              Retry
            </button>
          </p>
        ) : null}
        {home && (
          <>
            <header>
              <div>
                <small>
                  <Radio size={17} /> LIVE ACROSS INDIA
                </small>
                <h1>
                  Local work.
                  <br />
                  <em>Real people.</em>
                </h1>
                <p>
                  Find a shift around the corner or hire a whole crew. Explore
                  short-term work across five Indian cities.
                </p>
                <div className="pubActions">
                  <Link className="pubBtn" to="/jobs">
                    Browse jobs <ArrowRight size={18} />
                  </Link>
                  <Link to="/login">
                    {user ? "Open workspace" : "Sign in"}{" "}
                    <ArrowUpRight size={17} />
                  </Link>
                </div>
              </div>
              <Network cities={cities} selected={city} choose={choose} />
            </header>
            <div className="pubStats">
              {[
                ["Open jobs", stats?.open_jobs],
                ["Launch cities", stats?.active_cities],
                ["Categories", stats?.categories],
                ["Completed engagements", stats?.completed_engagements],
              ].map(([label, value]) => (
                <div key={label}>
                  <b>{value ?? "–"}</b>
                  {label}
                  {label === "Open jobs" && stats?.sample_jobs > 0 && (
                    <small>Includes {stats.sample_jobs} samples</small>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
        <Explorer
          {...{ cities, city, choose, home }}
          categories={categories.data || []}
        />
        {home && (
          <>
            <section>
              <small>EXPLORE BY SKILL</small>
              <h2>{stats?.categories ?? "20+"} job categories</h2>
              <div className="sectors">
                {categories.data?.map((c) => (
                  <Link key={c.id} to={"/jobs?category=" + c.id}>
                    {c.name}
                    <ArrowUpRight size={16} />
                  </Link>
                ))}
              </div>
            </section>
            <section>
              <small>GET STARTED</small>
              <h2>Choose your path</h2>
              <div className="pubGrid">
                {tracks.map(([Icon, name, copy, role]) => (
                  <article key={role}>
                    <Icon />
                    <h3>{name}</h3>
                    <p>{copy}</p>
                    <Link
                      to={
                        user
                          ? role === "worker"
                            ? "/onboarding/worker"
                            : "/onboarding/employer?tier=" + role
                          : "/register?track=" + role
                      }
                    >
                      Get started <ArrowRight size={16} />
                    </Link>
                  </article>
                ))}
              </div>
            </section>
            <section>
              <small>
                <ShieldCheck size={18} /> SANDBOX ONLY
              </small>
              <h2>How escrow works</h2>
              <div className="pubGrid">
                {[
                  "Agree on scope and sign",
                  "Simulate funding and start work",
                  "Confirm completion and release",
                ].map((s, i) => (
                  <article key={s}>
                    <small>0{i + 1}</small>
                    <h3>{s}</h3>
                  </article>
                ))}
              </div>
              <p>
                Preview the fee and worker payout before checkout. Disputes
                pause release for independent review. No real funds are
                collected, held or transferred.
              </p>
            </section>
            <Pillars />
            <Pricing />
            <section>
              <small>COMING SOON </small>
              <h2>Assisted onboarding</h2>
              <p>
                Planned Mee Seva and local kiosk support for people who want
                in-person help setting up a profile.
              </p>
            </section>
          </>
        )}
      </main>
      <PublicFooter />
    </>
  );
}
