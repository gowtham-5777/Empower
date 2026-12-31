import {
  formatRelativeTime,
  formatDate,
  formatEnumLabel,
} from "../utils/format";
function headline(t) {
  if (t === "New application") return "New application received";
  const m = t.match(/^(WORKER|EMPLOYER) verification (APPROVED|REJECTED)$/i);
  if (m)
    return (
      formatEnumLabel(m[1]) +
      " profile " +
      (m[2] === "APPROVED" ? "verified" : "rejected")
    );
  return t.replace(/\b[A-Z_]{3,}\b/g, formatEnumLabel);
}
import { Bell } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { alerts, read } from "../services/notificationService";
import { useAction } from "../services/useAction";
import { errorMessage } from "../services/api";
import { Modal } from "./common/UI";

export default function NotificationBell() {
  const [open, show] = useState(null);
  const navigate = useNavigate();
  const q = useQuery({
    queryKey: ["market", "alerts"],
    queryFn: alerts,
    refetchInterval: 5000,
  });
  const action = useAction();
  const count = q.data?.unread_count || 0;
  return (
    <>
      <button
        className="icon-button bell"
        aria-label={"Notifications, " + count + " unread"}
        onClick={(e) =>
          show({
            right: Math.max(
              12,
              window.innerWidth - e.currentTarget.getBoundingClientRect().right,
            ),
            top: e.currentTarget.getBoundingClientRect().bottom + 12,
          })
        }
      >
        <Bell size={18} />
        {count > 0 && <b>{count}</b>}
      </button>
      {open && (
        <Modal
          title="Notifications"
          tools={
            <button
              className="mark-all"
              disabled={!count || action.isPending}
              onClick={() => action.mutate(() => read())}
            >
              Mark all read
            </button>
          }
          variant="popover"
          style={open}
          close={() => show(false)}
        >
          <div className="stack alerts">
            {q.isPending && <p>Loading notifications…</p>}
            {(q.error || action.error) && (
              <p role="alert">{errorMessage(q.error || action.error)}</p>
            )}
            {q.data?.notifications.length === 0 && <p>No alerts yet.</p>}
            {q.data?.notifications.map((n) => (
              <button
                disabled={action.isPending}
                key={n.id}
                className={n.is_read ? "" : "unread"}
                onClick={() =>
                  action.mutate(() => read(n.id), {
                    onSuccess: () => {
                      show(false);
                      navigate(
                        n.link_path ||
                          (/^job /i.test(n.title)
                            ? "/employer/jobs"
                            : /^employer/i.test(n.title)
                              ? "/employer/dashboard"
                              : "/worker/dashboard"),
                      );
                    },
                  })
                }
              >
                {!n.is_read && (
                  <i
                    style={{
                      background:
                        n.title === "New message" ? "#059669" : "#6366f1",
                    }}
                  />
                )}
                {headline(n.title)}
                <small>{n.body}</small>
                <small title={formatDate(n.created_at)}>
                  {formatRelativeTime(n.created_at)}
                </small>
              </button>
            ))}
          </div>
        </Modal>
      )}
    </>
  );
}
