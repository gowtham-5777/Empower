import SummaryStrip from "../../components/SummaryStrip";
import { formatEnumLabel } from "../../utils/format";
import { Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { Badge } from "../../components/common/UI";
import { Trust } from "../Trust";
import { api } from "../../services/api";
import { useQuery } from "@tanstack/react-query";
import Jobs from "./Jobs";
import { Readiness } from "../Verification";
import Applications from "./Applications";
export default function Dashboard() {
  const stats = useQuery({
    queryKey: ["market", "trust"],
    queryFn: () => api.get("/profiles/worker").then((r) => r.data),
  });
  const profile = useAuth().user.worker_profile;
  return (
    <div className="stack">
      <div className="card row spread">
        <div>
          <span className="eyebrow">Worker profile</span>
          <h1>{profile.full_name}</h1>
        </div>
        <Badge>{formatEnumLabel(profile.verification_status)}</Badge>
      </div>
      <section className="card">
        <Trust p={stats.data} />
      </section>
      <SummaryStrip role="worker" tier={stats.data?.trust_tier} />
      <Readiness compact />
      <div className="row spread">
        <h2>Top matched jobs for you</h2>
        <Link to="/worker/jobs">Browse all →</Link>
      </div>
      <Jobs top />
      <div className="row spread">
        <h2>Recent applications</h2>
        <Link to="/worker/applications">Track all →</Link>
      </div>
      <Applications recent />
    </div>
  );
}
