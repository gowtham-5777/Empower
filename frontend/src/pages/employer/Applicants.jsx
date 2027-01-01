import { pluralize } from "../../utils/format";
import { useState } from "react";
import { useParams } from "react-router-dom";
import MessageButton from "../../components/MessageButton";
import { useQuery } from "@tanstack/react-query";
import { jobs } from "../../services/jobService";
import { bulk, decide } from "../../services/applicationService";
import { Trust, Conflict } from "../Trust";
import { api, errorMessage } from "../../services/api";
import { useAction } from "../../services/useAction";
import { Badge, Results } from "../../components/common/UI";
import { Select, label } from "../../components/common/Fields";
import Match from "../../components/common/Match";

const actions = {
  SHORTLIST: "SHORTLISTED",
  ACCEPT: "ACCEPTED",
  REJECT: "REJECTED",
};
export default function Applicants() {
  const { id } = useParams();
  const [recommended, tab] = useState(false),
    [selected, check] = useState([]),
    [status, filter] = useState(""),
    [sort, order] = useState("match_score");
  const job = useQuery({
    queryKey: ["market", "detail", id],
    queryFn: () => jobs("/" + id),
  });
  const query = useQuery({
    queryKey: ["market", "review", id, recommended, status, sort],
    queryFn: () =>
      jobs(
        "/" + id + (recommended ? "/recommended-workers" : "/applications"),
        recommended ? {} : { status: status || undefined, sort_by: sort },
      ),
  });
  const action = useAction(() => check([]));
  const remaining = job.data?.vacancies - job.data?.vacancies_filled;
  const picked = query.data?.filter((a) => selected.includes(a.id)) ?? [];
  function buttons(row) {
    const batch = !row;
    const rows = batch ? picked : [row];
    return Object.entries(actions).map(([key, target]) => {
      const disabled =
        action.isPending ||
        !rows.length ||
        (key !== "REJECT" && job.data?.status !== "OPEN") ||
        (key === "SHORTLIST" && rows.some((a) => a.status !== "APPLIED")) ||
        (key === "ACCEPT" && rows.length > remaining);
      return (
        <button
          key={key}
          className={key === "ACCEPT" ? "primary-button" : ""}
          disabled={disabled}
          onClick={() =>
            action.mutate(() =>
              batch
                ? bulk(
                    id,
                    rows.map((a) => a.id),
                    key,
                  )
                : decide(row.id, target),
            )
          }
        >
          {batch ? "Bulk " : ""}
          {label(key)}
        </button>
      );
    });
  }
  return (
    <div className="stack">
      <span className="eyebrow">Candidate review</span>
      {job.error && <p role="alert">{errorMessage(job.error)}</p>}
      {job.data && (
        <>
          <h1>{job.data.title}</h1>
          <p>
            {remaining} of {pluralize(job.data.vacancies, "opening")} remaining
            · {label(job.data.status)}
          </p>
        </>
      )}
      <div className="row">
        {["Applicants", "Recommended workers"].map((name, i) => (
          <button
            key={name}
            aria-pressed={recommended === !!i}
            onClick={() => {
              tab(!!i);
              check([]);
              action.reset();
            }}
          >
            {name}
          </button>
        ))}
      </div>
      {!recommended && (
        <>
          <div className="row">
            <Select
              title="Status"
              options={[
                "APPLIED",
                "SHORTLISTED",
                "ACCEPTED",
                "REJECTED",
                "WITHDRAWN",
              ]}
              value={status}
              change={(s) => {
                filter(s);
                check([]);
              }}
            />
            <label>
              Sort by
              <select value={sort} onChange={(e) => order(e.target.value)}>
                <option value="match_score">Best match</option>
                <option value="newest">Newest</option>
              </select>
            </label>
          </div>
          <div className="row toolbar">
            <strong>{picked.length} selected</strong>
            {buttons()}
            {picked.length > remaining && (
              <small>Selection exceeds capacity</small>
            )}
          </div>
        </>
      )}
      {action.error && <p role="alert">{errorMessage(action.error)}</p>}
      <Results
        query={query}
        empty={
          recommended
            ? "No available workers in this city and category."
            : "No applications in this view."
        }
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Worker</th>
                <th>Match</th>
                {!recommended && <th>Decision</th>}
              </tr>
            </thead>
            <tbody>
              {query.data?.map((a) => {
                const w = a.worker,
                  active = ["APPLIED", "SHORTLISTED"].includes(a.status);
                return (
                  <tr key={a.id ?? w.user_id}>
                    <td>
                      <div className="stack">
                        <strong>
                          {active && (
                            <input
                              aria-label={"Select " + w.full_name}
                              type="checkbox"
                              checked={selected.includes(a.id)}
                              onChange={(e) =>
                                check(
                                  e.target.checked
                                    ? [...selected, a.id]
                                    : selected.filter((x) => x !== a.id),
                                )
                              }
                            />
                          )}{" "}
                          {w.full_name}
                        </strong>
                        <Badge>{label(w.verification_status)}</Badge>
                        <small>
                          {pluralize(w.experience_years, "year")} ·{" "}
                          {w.skills.join(", ")}
                        </small>
                        {w.phone}
                        <Trust p={w} />
                        <Conflict a={a} />
                      </div>
                    </td>
                    <td>
                      <Match item={a} />
                      {a.cover_note && <p>{a.cover_note}</p>}
                    </td>
                    {!recommended && (
                      <td>
                        <div className="row">
                          <Badge>{label(a.status)}</Badge>
                          <MessageButton role="employer" item={a} />
                          {active && buttons(a)}
                          {a.status === "SHORTLISTED" && (
                            <button
                              disabled={action.isPending}
                              onClick={() =>
                                action.mutate(() =>
                                  api.post(
                                    "/applications/" + a.id + "/standby",
                                  ),
                                )
                              }
                            >
                              {a.is_standby
                                ? "Remove from Standby"
                                : "Mark as Standby"}
                            </button>
                          )}
                          {a.is_standby &&
                            remaining > 0 &&
                            job.data?.status === "OPEN" && (
                              <button
                                disabled={action.isPending}
                                onClick={() =>
                                  action.mutate(() =>
                                    api.post(
                                      "/jobs/" +
                                        id +
                                        "/applications/" +
                                        a.id +
                                        "/promote-standby",
                                    ),
                                  )
                                }
                              >
                                Promote Standby
                              </button>
                            )}
                        </div>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Results>
    </div>
  );
}
