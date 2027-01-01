import { formatEnumLabel as label } from "../utils/format";
export function Conflict({ a }) {
  return a.has_schedule_conflict ? (
    <span className="rounded-lg bg-amber-100 p-2 text-amber-950">
      Schedule conflict · {a.conflict_summary}
    </span>
  ) : null;
}
export function Trust({ p }) {
  if (!p) return null;
  return (
    <div className="grid gap-2">
      <div className="row">
        <strong className="score">{label(p.trust_tier)} trust tier</strong>
        <small>
          {p.completion_rate_pct}% completion · {p.no_show_count} no-shows
        </small>
      </div>
      {["punctuality", "work_quality", "conduct", "reliability"].map((k) => {
        const n = p.behavioral_summary_json?.[k];
        return (
          <div className="row spread" key={k}>
            <small>{label(k)}</small>
            <div className="row">
              <progress
                aria-label={label(k)}
                max={5}
                value={n || 0}
                className="w-20 accent-indigo-600"
              />
              <small>{n ?? "—"}</small>
            </div>
          </div>
        );
      })}
    </div>
  );
}
