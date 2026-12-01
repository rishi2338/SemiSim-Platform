// Frontend shell reference. Requires a Stage component at ./Stage.
import {
  createContext, useContext, useState, useCallback,
  type ReactNode, type SVGProps,
} from "react";
import { Stage } from "./Stage";

type ViewId = "overview" | "band" | "simulation" | "results";
interface View {
  id: ViewId;
  label: string;
  icon: (p: SVGProps<SVGSVGElement>) => ReactNode;
  stage: ReactNode;
  column: ReactNode;
}
const AppContext = createContext<{ view: ViewId; navigate: (id: ViewId) => void }>({
  view: "overview", navigate: () => {},
});
export const useApp = () => useContext(AppContext);
const stroke = {
  fill: "none", stroke: "currentColor", strokeWidth: 1.5,
  strokeLinecap: "round" as const,
};
const IconOverview = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 20 20" {...p}>
    <circle cx="10" cy="10" r="2.5" {...stroke} />
    <ellipse cx="10" cy="10" rx="8" ry="3.2" {...stroke} />
    <ellipse cx="10" cy="10" rx="8" ry="3.2" transform="rotate(60 10 10)" {...stroke} />
    <ellipse cx="10" cy="10" rx="8" ry="3.2" transform="rotate(120 10 10)" {...stroke} />
  </svg>
);
const IconBand = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 20 20" {...p}>
    <path d="M2 14 C6 14 6 6 10 6 C14 6 14 14 18 14" {...stroke} />
    <path d="M2 8 C6 8 6 16 10 16 C14 16 14 8 18 8" {...stroke} />
  </svg>
);
const IconSim = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 20 20" {...p}>
    <path d="M10 2 L16 6 V14 L10 18 L4 14 V6 Z" {...stroke} />
    <path d="M10 2 V10 V18 M4 6 L10 10 L16 6" {...stroke} />
  </svg>
);
const IconResults = (p: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 20 20" {...p}>
    <path d="M2 17 H18 M5 17 V10 M10 17 V5 M15 17 V13" {...stroke} />
  </svg>
);
const Placeholder = ({ title }: { title: string }) => (
  <div className="col-panel">
    <h1 className="page-title">{title}</h1>
    <p className="page-note">Panel pending implementation phase.</p>
  </div>
);
const VIEWS: View[] = [
  { id: "overview", label: "Overview", icon: IconOverview, stage: <Placeholder title="Overview" />, column: <Placeholder title="Materials" /> },
  { id: "band", label: "Band", icon: IconBand, stage: <Placeholder title="Band" />, column: <Placeholder title="Controls" /> },
  { id: "simulation", label: "Simulation", icon: IconSim, stage: <Placeholder title="Simulation" />, column: <Placeholder title="Parameters" /> },
  { id: "results", label: "Results", icon: IconResults, stage: <Placeholder title="Results" />, column: <Placeholder title="Export" /> },
];
export function Shell() {
  const [view, setView] = useState<ViewId>("overview");
  const navigate = useCallback((id: ViewId) => {
    const next = () => setView(id);
    if (!document.startViewTransition) { next(); return; }
    document.startViewTransition(next);
  }, []);
  const current = VIEWS.find((v) => v.id === view) ?? VIEWS[0];
  return (
    <AppContext.Provider value={{ view, navigate }}>
      <div className="shell">
        <nav className="rail" aria-label="Primary">
          <div className="rail-mark" aria-hidden="true" />
          <ul className="rail-items" role="tablist">
            {VIEWS.map((v) => (
              <li key={v.id}>
                <button className="nav-item" role="tab" aria-selected={v.id === view}
                  aria-label={v.label} title={v.label} onClick={() => navigate(v.id)}>
                  <v.icon width={20} height={20} />
                  <span className="nav-item-label">{v.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>
        <main className="stage" data-view={view}>
          <Stage activeView={view} />
          <div className="stage-content">{current.stage}</div>
        </main>
        <aside className="column" aria-label="Context controls">
          <div className="col-panel" key={view}>{current.column}</div>
        </aside>
      </div>
    </AppContext.Provider>
  );
}
