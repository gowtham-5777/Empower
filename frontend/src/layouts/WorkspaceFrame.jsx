import BrandLogo from "../components/common/BrandLogo";
import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  MessagesSquare,
  FileSignature,
  BriefcaseBusiness,
  ClipboardList,
  PlusCircle,
  LogOut,
  Menu,
  UserRound,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import NotificationBell from "../components/NotificationBell";
import WorkspaceSwitcher from "./WorkspaceSwitcher";
import { Modal } from "../components/common/UI";
const common = {
  dashboard: ["Overview", LayoutDashboard],
  verification: ["Verification Center", UserRound],
  engagements: ["Agreements", FileSignature],
  messages: ["Messages", MessagesSquare],
};
const pages = {
  worker: {
    ...common,
    jobs: ["Find jobs", BriefcaseBusiness],
    applications: ["Applications", ClipboardList],
  },
  employer: {
    ...common,
    jobs: ["Manage jobs", BriefcaseBusiness],
    "jobs/new": ["Post a job", PlusCircle],
  },
};
export function WorkspaceFrame({ mode, children, sections }) {
  const { user, logout, signingOut } = useAuth(),
    [open, set] = useState(false);
  const admin = mode === "admin";
  const links =
    sections ??
    (user[mode + "_profile"]?.onboarding_completed ? pages[mode] : {});
  const navigation = (
    <>
      <div className="workspace-label">
        {admin
          ? "Admin Console"
          : mode === "worker"
            ? "Worker workspace"
            : "Employer workspace"}
      </div>
      <nav>
        {Object.entries(links).map(([path, [name, Icon]]) => (
          <NavLink
            key={path}
            onClick={() => set(false)}
            className="side-link"
            end
            to={"/" + mode + "/" + path}
          >
            <Icon size={18} />
            {name}
          </NavLink>
        ))}
        <NavLink
          className="side-link"
          to="/settings/security"
          state={{ mode }}
          onClick={() => set(false)}
        >
          <UserRound size={18} />
          Account security
        </NavLink>
      </nav>
      <div className="sidebar-foot">
        <UserRound size={19} />
        <span>{user.email}</span>
      </div>
    </>
  );
  return (
    <div className={"workspace " + mode}>
      <header className="topbar">
        <button
          className="mobile-menu"
          aria-label="Open navigation"
          onClick={() => set(true)}
        >
          <Menu />
        </button>
        <Link className="brand" to="/">
          <BrandLogo size="sm" />
        </Link>
        <div className="top-actions">
          <WorkspaceSwitcher mode={mode} />
          <NotificationBell />
          <button
            className="signout"
            onClick={logout}
            disabled={signingOut}
            title="Sign out"
          >
            <LogOut size={17} /> Sign out
          </button>
        </div>
      </header>
      <div className="workspace-grid">
        <aside className="sidebar">{navigation}</aside>
        {open && (
          <Modal title="Navigation" variant="drawer" close={() => set(false)}>
            <div className="drawer-content">{navigation}</div>
          </Modal>
        )}
        <main className={"workspace-main" + (admin ? " ops" : "")}>
          {children}
        </main>
      </div>
    </div>
  );
}
