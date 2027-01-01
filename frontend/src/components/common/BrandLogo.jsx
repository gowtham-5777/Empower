import { useId } from "react";

export default function BrandLogo({
  variant = "light",
  size = "md",
  showWordmark = variant !== "icon",
}) {
  const id = useId();
  const icon = variant === "icon",
    dark = icon || variant === "dark",
    print = variant === "print";
  const width = { sm: 30, md: 38, lg: 58 }[size];
  const ink = print ? "#0F172A" : dark ? "#F8FAFC" : "#161B33";
  return (
    <span
      className="brandLogo"
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 8,
        color: dark ? "#FFFFFF" : ink,
        fontSize: width * 0.55,
        fontWeight: 900,
        letterSpacing: "-.045em",
      }}
    >
      <svg
        role="img"
        aria-label="EMPOWER"
        width={width}
        height={width}
        viewBox="0 0 100 100"
      >
        <defs>
          <linearGradient id={id} x2="0" y2="100%">
            <stop stopColor={dark ? "#818CF8" : "#4F46E5"} />
            <stop offset="1" stopColor={dark ? "#34D399" : "#6366F1"} />
          </linearGradient>
        </defs>
        {icon && <rect width="100" height="100" rx="22" fill="#161B33" />}
        <g transform={icon ? "translate(11 11) scale(.78)" : undefined}>
          <path
            fill={ink}
            d="M3 33 L44 6 Q48 3 48 8 V87 L36 95 V25 L31 29 V67 L19 59 V37 L14 40.5 V56 L3 49 Z"
          />
          <path
            fill={print ? ink : "url(#" + id + ")"}
            d="M52 8 Q52 3 56 6 L97 33 V48 L68 68 V54 L86 41 L64 26 V95 L52 87 Z"
          />
        </g>
      </svg>
      {showWordmark && (
        <b aria-hidden="true">
          EMPOWER
          <i style={{ fontStyle: "normal", color: print ? ink : "#10B981" }}>
            .
          </i>
        </b>
      )}
    </span>
  );
}
