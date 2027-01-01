import { useQuery } from "@tanstack/react-query";
import { agreements } from "../services/engagementService";
import { formatINR, formatEnumLabel } from "../utils/format";

export default function SummaryStrip({ role, tier, active }) {
  const { data, error } = useQuery({
    queryKey: ["market", "agreements", role],
    queryFn: () => agreements(role),
  });
  if (error) return <p role="alert">Agreement totals unavailable.</p>;
  if (!data) return <p>Loading sandbox totals…</p>;
  const sum = (amount) =>
    formatINR(
      data.reduce(
        (cents, row) => cents + Math.round(Number(amount(row)) * 100),
        0,
      ) / 100,
    );
  const released = sum((e) => e.released_worker_amount);
  const worker = role === "worker";
  const metrics = worker
    ? {
        "Completed gigs": data.filter((e) => e.status === "COMPLETED").length,
        "Sandbox released": released,
        "In escrow": sum((e) =>
          [
            "FUNDS_HELD",
            "WORK_STARTED",
            "COMPLETION_REQUESTED",
            "DISPUTED",
          ].includes(e.escrow?.status)
            ? e.escrow.net_worker_amount
            : 0,
        ),
        "Trust tier": formatEnumLabel(tier) || "—",
      }
    : {
        "Active jobs": active,
        "Total hires": data.length,
        "Sandbox funded": sum((e) =>
          e.escrow && e.escrow.status !== "INITIATED"
            ? e.escrow.gross_amount
            : 0,
        ),
        Released: released,
      };
  return (
    <dl
      className="totals"
      aria-label={worker ? "Earnings summary" : "Hiring spend"}
    >
      {Object.entries(metrics).map(([name, value]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
