import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import { errorMessage } from "../../services/api";
export const Badge = ({ children }) => (
  <span className="badge">{children}</span>
);
export function Results({ query, children, empty = "No results yet." }) {
  if (query.isPending)
    return <div className="skeleton" role="status" aria-label="Loading" />;
  if (query.isError)
    return (
      <p role="alert">
        {errorMessage(query.error)}{" "}
        <button onClick={() => query.refetch()}>Retry</button>
      </p>
    );
  return (query.data.items ?? query.data).length === 0 ? (
    <div className="next-card empty">{empty}</div>
  ) : (
    children
  );
}
export function Pagination({ page, limit, total, change }) {
  return (
    total > limit && (
      <div className="row">
        <button disabled={page === 1} onClick={() => change(page - 1)}>
          Previous
        </button>
        Page {page} of {Math.ceil(total / limit)}
        <button
          disabled={page * limit >= total}
          onClick={() => change(page + 1)}
        >
          Next
        </button>
      </div>
    )
  );
}
export function Modal({
  children,
  title,
  subtitle,
  tools,
  close,
  variant = "",
  style,
}) {
  const ref = useRef();
  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      className={"sheet " + variant}
      style={style}
      aria-label={title}
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <header>
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {tools}
        <button type="button" aria-label="Close" onClick={close}>
          <X size={20} />
        </button>
      </header>
      <div className="sheet-body">{children}</div>
    </dialog>
  );
}
