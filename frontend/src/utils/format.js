export function formatINR(amount, { isPaise = false } = {}) {
  if (amount == null || !Number.isFinite(Number(amount))) return "—";
  return (Number(amount) / (isPaise ? 100 : 1)).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
  });
}
const names = {
  PAN: "PAN",
  TRADE_CERT: "Trade Certificate",
  VOTER_ID: "Voter ID",
  STUDENT_ID: "Student ID",
  SHOP_EST_LICENSE: "Shop and Establishment License",
  PENDING_SIGNATURE: "Awaiting Signatures",
  FUNDS_HELD: "Funds Held in Escrow",
  PENDING: "Pending Review",
  GSTIN: "GST Registration",
  GST: "GST Registration",
  FULL_RELEASE: "Full Release to Worker",
  PARTIAL_SPLIT: "Custom Partial Split",
  FULL_REFUND: "Full Refund to Employer",
  CITY_ID: "City",
};
export function formatEnumLabel(value) {
  const s = String(value ?? "");
  return (
    names[s.toUpperCase()] ??
    s
      .toLowerCase()
      .replaceAll("_", " ")
      .replace(/\b\w/g, (c) => c.toUpperCase())
  );
}
export const pluralize = (n, one, many = one + "s") =>
  n + " " + (Number(n) === 1 ? one : many);
// SQLite serializes UTC timestamps without an offset.
function instant(iso) {
  return new Date(
    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?$/.test(iso) ? iso + "Z" : iso,
  );
}
export function formatDate(iso) {
  if (!iso) return "—";
  const day = /^\d{4}-\d\d-\d\d$/.test(iso);
  const d = day ? new Date(iso + "T00:00:00") : instant(iso);
  if (isNaN(d)) return "—";
  const date = d.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
  return day
    ? date
    : date +
        ", " +
        d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}
export function formatRelativeTime(iso) {
  const mins = Math.floor((Date.now() - instant(iso).getTime()) / 60000);
  if (mins < 1) return "Just now";
  if (mins < 60) return mins + "m ago";
  if (mins < 1440) return Math.floor(mins / 60) + "h ago";
  return formatDate(iso);
}
