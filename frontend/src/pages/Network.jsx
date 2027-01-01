import { pluralize } from "../utils/format";
import {
  Component,
  lazy,
  Suspense,
  useEffect,
  useState,
  useCallback,
} from "react";
const Scene = lazy(() => import("./HeroScene3D"));
const positions = {
  Delhi: [48, 15],
  Chennai: [78, 69],
  Bangalore: [40, 81],
  Mumbai: [16, 45],
  Hyderabad: [59, 43],
};
class Boundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
function Flat({ nodes }) {
  return (
    <svg viewBox="0 0 100 100" className="flat" aria-hidden="true">
      {[42, 34, 26, 18].map((r) => (
        <circle key={r} cx="50" cy="50" r={r} />
      ))}
      {nodes.map(({ xy: [x, y] }, i) => {
        const [u, v] = nodes[(i + 1) % nodes.length].xy;
        return <path key={i} d={`M${x} ${y} Q50 25 ${u} ${v}`} />;
      })}
    </svg>
  );
}
export default function Network({ cities, selected, choose }) {
  const loaded = useCallback(() => setReady(true), []);
  const failed = useCallback(() => set(false), []);
  const [ready, setReady] = useState(false);
  const [enabled, set] = useState(false);
  useEffect(() => {
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    function detect() {
      try {
        const ctx =
          !media.matches &&
          document.createElement("canvas").getContext("webgl2");
        setReady(false);
        set(!!ctx);
        if (ctx) ctx.getExtension("WEBGL_lose_context")?.loseContext();
      } catch {
        set(false);
      }
    }
    detect();
    media.addEventListener("change", detect);
    return () => media.removeEventListener("change", detect);
  }, []);
  const nodes = Object.entries(positions).flatMap(([name, xy]) => {
    const city = cities.find((c) => c.name === name);
    return city ? [{ ...city, xy }] : [];
  });
  const fallback = <Flat nodes={nodes} />;
  return (
    <div
      className={"network" + (ready && enabled ? " ready" : "")}
      aria-label="City network"
    >
      {enabled ? (
        <Boundary fallback={fallback}>
          <>
            {fallback}
            <Suspense fallback={null}>
              <Scene
                choose={choose}
                ready={loaded}
                nodes={nodes}
                selected={selected}
                failed={failed}
              />
            </Suspense>
          </>
        </Boundary>
      ) : (
        fallback
      )}
      <span className="city-hint">
        Hover or click any city to explore listings
      </span>
      {nodes
        .filter((n) => n.id === selected && n.top_categories.length)
        .map((n) => (
          <aside key={n.id}>
            <small>Top category · {n.name}</small>
            {n.top_categories[0].name}
          </aside>
        ))}
      {nodes.map(({ xy: [x, y], name, id, sample_jobs, open_jobs }) => (
        <button
          key={id}
          style={{ left: x + "%", top: y + "%" }}
          aria-pressed={id === selected}
          onMouseEnter={() => choose(id)}
          onFocus={() => choose(id)}
          onClick={() => choose(id)}
        >
          {name}
          <small>
            {pluralize(open_jobs, "open job")}
            {sample_jobs > 0 && (
              <b className="pilot">Pilot sample · {sample_jobs}</b>
            )}
          </small>
        </button>
      ))}
    </div>
  );
}
