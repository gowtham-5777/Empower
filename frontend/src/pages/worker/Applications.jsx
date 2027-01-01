import { formatDate } from "../../utils/format";
import MessageButton from "../../components/MessageButton";
import { Conflict } from "../Trust";
import { useQuery } from "@tanstack/react-query";
import { mine, withdraw } from "../../services/applicationService";
import { useAction } from "../../services/useAction";
import { errorMessage } from "../../services/api";
import { Badge, Results } from "../../components/common/UI";
import { pay, label } from "../../components/common/Fields";
export default function Applications({ recent = false }) {
  const query = useQuery({
    queryKey: ["market", "applications"],
    queryFn: mine,
  });
  const action = useAction();
  return (
    <div className="stack">
      {!recent && <h1>My applications</h1>}
      {action.error && <p role="alert">{errorMessage(action.error)}</p>}
      <Results query={query} empty="Your applications will appear here.">
        {query.data?.slice(0, recent ? 3 : undefined).map((a) => (
          <article className="card row spread" key={a.id}>
            <div>
              <h2>{a.job.title}</h2>
              <p>
                {pay(a.job)} · Applied {formatDate(a.applied_at)}
              </p>
            </div>
            <Badge>{label(a.status)}</Badge>
            <Conflict a={a} />
            <MessageButton role="worker" item={a} />
            {!recent && ["APPLIED", "SHORTLISTED"].includes(a.status) && (
              <button
                disabled={action.isPending}
                onClick={() => action.mutate(() => withdraw(a.id))}
              >
                Withdraw
              </button>
            )}
          </article>
        ))}
      </Results>
    </div>
  );
}
