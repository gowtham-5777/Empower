import { formatDate, formatRelativeTime } from "../utils/format";
import { useState, useRef, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { threads, messages, send } from "../services/chatService";
import { useAuth } from "../context/AuthContext";
import { useAction } from "../services/useAction";
import { errorMessage } from "../services/api";
import { Results } from "../components/common/UI";

function Thread({ thread }) {
  const { user } = useAuth();
  const [body, type] = useState("");
  const [offset, page] = useState(0);
  const id = thread.id;
  const log = useRef(null);
  const q = useQuery({
    queryKey: ["market", "messages", id, offset],
    queryFn: () => messages(id, offset),
    staleTime: 0,
    refetchOnMount: "always",
    refetchInterval: 5000,
  });
  const action = useAction(() => {
    type("");
    page(0);
  });
  const last = q.data?.at(-1)?.id;
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [last]);
  return (
    <article className="stack card">
      <h2>{thread.counterpart_name}</h2>
      <p>{thread.job_title}</p>
      <div className="row">
        {q.data?.length === 50 && (
          <button onClick={() => page(offset + 50)}>Older</button>
        )}
        {offset > 0 && <button onClick={() => page(offset - 50)}>Newer</button>}
      </div>
      <div className="stack history" role="log" ref={log}>
        <Results query={q} empty="No messages on this page.">
          {q.data?.map((m) => (
            <div
              key={m.id}
              className={m.sender_id === user.id ? "bubble own" : "bubble"}
            >
              {m.body}
              {m.safety_warning && (
                <strong className="block rounded-lg bg-amber-100 p-2 text-amber-950">
                  {m.safety_warning}
                </strong>
              )}
              <small title={formatDate(m.created_at)}>
                {formatRelativeTime(m.created_at)}
              </small>
            </div>
          ))}
        </Results>
      </div>
      <form
        className="row"
        onSubmit={(ev) => {
          ev.preventDefault();
          action.mutate(() => send(id, body));
        }}
      >
        <input
          disabled={action.isPending}
          style={{ flex: 1, minWidth: 120 }}
          aria-label="Message"
          placeholder="Write a message"
          value={body}
          maxLength={4000}
          onChange={(e) => type(e.target.value)}
        />
        <button
          className="primary-button"
          disabled={!body.trim() || action.isPending}
        >
          Send
        </button>
      </form>
      {action.error && <p role="alert">{errorMessage(action.error)}</p>}
    </article>
  );
}
export default function Messages({ role }) {
  const [params, set] = useSearchParams();
  const q = useQuery({
    queryKey: ["market", "threads", role],
    queryFn: () => threads(role),
    staleTime: 0,
    refetchInterval: 5000,
    refetchOnMount: "always",
  });
  const id = Number(params.get("thread"));
  const selected = id ? q.data?.find((t) => t.id === id) : q.data?.[0];
  return (
    <section className="stack">
      <h1>Messages</h1>
      <Results
        query={q}
        empty="Start a conversation from an application or agreement."
      >
        <div className="inbox">
          <div className="stack">
            {q.data?.map((t) => (
              <button
                key={t.id}
                aria-pressed={selected?.id === t.id}
                onClick={() => set({ thread: t.id })}
              >
                {t.counterpart_name}
                <small>{t.job_title}</small>
                <small>{t.last_message}</small>
                <small title={formatDate(t.timestamp)}>
                  {formatRelativeTime(t.timestamp)}
                </small>
              </button>
            ))}
          </div>
          {selected && <Thread key={selected.id} thread={selected} />}
        </div>
      </Results>
    </section>
  );
}
