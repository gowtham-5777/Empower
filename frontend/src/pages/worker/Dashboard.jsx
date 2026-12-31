import { formatEnumLabel } from "../../utils/format";
import { Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { Badge } from "../../components/common/UI";
import Jobs from "./Jobs";
import Applications from "./Applications";
export default function Dashboard() {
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
