import { useState } from "react";
import { useReferences } from "../../services/referenceService";
export const types = [
  "DAILY_WAGE",
  "PART_TIME",
  "TEMPORARY",
  "SEASONAL",
  "CONTRACTUAL",
  "TASK_BASED",
  "FULL_TIME",
];
export const units = ["HOURLY", "DAILY", "WEEKLY", "MONTHLY", "FIXED"];
import {
  formatEnumLabel as label,
  formatINR as money,
} from "../../utils/format";
export { label, money };
export const pay = (j) =>
  money(j.compensation_min) +
  (j.compensation_min != j.compensation_max
    ? " – " + money(j.compensation_max)
    : "") +
  " · " +
  label(j.pay_frequency);
export function Select({
  title,
  value,
  options = [],
  change,
  required = false,
  disabled = false,
}) {
  return (
    <label>
      {title}
      <select
        required={required}
        disabled={disabled}
        value={value ?? ""}
        onChange={(e) => change(e.target.value)}
      >
        <option value="">{required ? "Choose…" : "All"}</option>
        {options.map((o) => (
          <option key={o.id ?? o} value={o.id ?? o}>
            {o.name ?? label(o)}
          </option>
        ))}
      </select>
    </label>
  );
}
export function Fields({ form, update, locked = false, required = false }) {
  const { cities, localities, categories } = useReferences(form.city_id);
  const [search, setSearch] = useState("");
  const list = categories.data ?? [];
  const field = (key, title, options, disabled = false) => (
    <Select
      {...{ title, options, required }}
      disabled={
        disabled ||
        (locked && ["city_id", "locality_id", "pay_frequency"].includes(key))
      }
      value={form[key]}
      change={(value) =>
        update({
          [key]: value,
          ...(key === "city_id" ? { locality_id: "" } : {}),
        })
      }
    />
  );
  return (
    <>
      {[cities, localities, categories].some((x) => x.isError) && (
        <p role="alert">Could not load choices. Refresh to try again.</p>
      )}
      <label>
        Search categories
        <input
          type="search"
          placeholder="e.g. Driving"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </label>
      {field(
        "category_id",
        "Category",
        list.filter(
          (o) =>
            o.id == form.category_id ||
            o.name.toLowerCase().includes(search.toLowerCase()),
        ),
      )}
      {field("city_id", "City", cities.data)}
      {field("locality_id", "Locality", localities.data, !form.city_id)}
      {field("employment_type", "Employment type", types)}
      {field("pay_frequency", "Pay frequency", units)}
      {!required && (
        <div className="row wide">
          {list.slice(0, 6).map((c) => (
            <button
              type="button"
              key={c.id}
              aria-pressed={form.category_id == c.id}
              onClick={() => {
                setSearch("");
                update({ category_id: form.category_id == c.id ? "" : c.id });
              }}
            >
              {c.name.split(/ &|,/)[0]}
            </button>
          ))}
        </div>
      )}
    </>
  );
}
