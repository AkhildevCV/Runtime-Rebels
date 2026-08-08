import {
  Search,
  Package,
  Cpu,
  ShieldAlert,
  Radar,
  Wrench,
  FlaskConical,
  GitPullRequest,
} from "lucide-react";

const steps = [
  { icon: Search, label: "Scan", status: "done" },
  { icon: Package, label: "SBOM", status: "done" },
  { icon: Cpu, label: "Analyze", status: "done" },
  { icon: ShieldAlert, label: "CVE", status: "done" },
  { icon: Radar, label: "Reachability", status: "done" },
  { icon: Wrench, label: "Patch", status: "running" },
  { icon: FlaskConical, label: "QA", status: "waiting" },
  { icon: GitPullRequest, label: "PR", status: "waiting" },
];

const statusStyle = {
  done: "border-green-500 text-green-400",
  running: "border-yellow-500 text-yellow-400 animate-pulse",
  waiting: "border-gray-700 text-gray-500",
};

export default function AgentPipeline() {
  return (
    <div className="bg-[var(--card-bg)] border border-[var(--border)] rounded-2xl p-6">
      <h2 className="text-lg font-semibold mb-8">AI Agent Pipeline</h2>

      <div className="flex justify-between items-start overflow-x-auto">
        {steps.map((step, index) => {
          const Icon = step.icon;
          return (
            <div
              key={step.label}
              className="flex flex-col items-center flex-1 relative min-w-[64px]"
            >
              {index < steps.length - 1 && (
                <div className="absolute top-7 left-1/2 w-full h-[2px] bg-gray-700" />
              )}

              <div
                className={`relative z-10 w-14 h-14 rounded-full border-2 flex items-center justify-center bg-[var(--card-bg)] ${statusStyle[step.status]}`}
              >
                <Icon size={20} />
              </div>

              <p className="text-xs text-[var(--text-secondary)] mt-3 text-center">
                {step.label}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
