import { Radar, Wrench, GitPullRequest, ShieldCheck, PackageSearch } from "lucide-react";

const activity = [
  {
    icon: GitPullRequest,
    color: "text-purple-400",
    text: "Release Manager opened PR #42 for lodash patch bump",
    time: "2 min ago",
  },
  {
    icon: Radar,
    color: "text-cyan-400",
    text: "Reachability Agent confirmed CVE-2024-3121 is reachable",
    time: "6 min ago",
  },
  {
    icon: Wrench,
    color: "text-yellow-400",
    text: "Patch Generator is drafting a fix for axios@0.21.1",
    time: "9 min ago",
  },
  {
    icon: ShieldCheck,
    color: "text-green-400",
    text: "Security Auditor cleared patch branch fix/cve-2024-1122",
    time: "14 min ago",
  },
  {
    icon: PackageSearch,
    color: "text-blue-400",
    text: "SBOM regenerated for github.com/demo/project",
    time: "21 min ago",
  },
];

export default function LiveActivity() {
  return (
    <div className="bg-[var(--card-bg)] border border-[var(--border)] rounded-2xl p-6">
      <h2 className="text-lg font-semibold mb-4">Live Activity</h2>

      <ul className="space-y-4 max-h-64 overflow-y-auto pr-1">
        {activity.map((item, i) => {
          const Icon = item.icon;
          return (
            <li key={i} className="flex items-start gap-3">
              <div className={`mt-0.5 shrink-0 ${item.color}`}>
                <Icon size={16} />
              </div>
              <div className="flex-1">
                <p className="text-sm text-white leading-snug">{item.text}</p>
                <p className="text-xs text-[var(--text-secondary)] mt-0.5">{item.time}</p>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
