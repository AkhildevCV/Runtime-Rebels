import { useEffect, useMemo, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  FolderGit2,
  GitPullRequest,
  Radar,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";
import AppShell from "../components/AppShell";
import StatCard from "../components/StatCard";
import AgentPipeline from "../components/AgentPipeline";
import RiskOverview from "../components/RiskOverview";
import VulnerabilityTrend from "../components/VulnerabilityTrend";
import LiveActivity from "../components/LiveActivity";

export default function Dashboard({
  onNavigate,
  repositories = [],
  pullRequests = [],
  onOpenRepository,
}) {
  const [selectedName, setSelectedName] = useState(
    repositories[0]?.name || ""
  );

  useEffect(() => {
    if (!repositories.some((repository) => repository.name === selectedName)) {
      setSelectedName(repositories[0]?.name || "");
    }
  }, [repositories, selectedName]);

  const selectedRepository =
    repositories.find((repository) => repository.name === selectedName) ||
    repositories[0];

  const stats = useMemo(
    () => ({
      total: repositories.length,
      critical: repositories.filter(
        (repository) =>
          typeof repository.score === "number" && repository.score < 60
      ).length,
      healthy: repositories.filter(
        (repository) => repository.status === "Healthy"
      ).length,
      pendingPrs: pullRequests.filter(
        (pullRequest) => pullRequest.status !== "Merged"
      ).length,
    }),
    [repositories, pullRequests]
  );

  const score = selectedRepository?.score;

  const scoreColor =
    score == null
      ? "text-cyan-400"
      : score < 60
      ? "text-red-400"
      : score < 70
      ? "text-yellow-400"
      : "text-green-400";

  return (
    <AppShell
      activePage="Dashboard"
      onNavigate={onNavigate}
      repositories={repositories}
      onOpenRepository={onOpenRepository}
    >
      <div className="bg-[var(--card-bg)] border border-[var(--border)] rounded-2xl p-6 mb-8">
        <div className="flex flex-col xl:flex-row xl:items-end xl:justify-between gap-5">
          <div>
            <p className="text-[var(--text-secondary)] text-sm mb-2">
              Selected repository
            </p>

            <h2 className="text-2xl font-semibold">
              {selectedRepository?.name || "No repositories connected"}
            </h2>

            <p className="text-sm text-[var(--text-secondary)] mt-2">
              {selectedRepository
                ? `Branch: ${selectedRepository.branch} - Last scan: ${selectedRepository.scan}`
                : "Add a repository to begin monitoring."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedName}
              onChange={(event) => setSelectedName(event.target.value)}
              className="max-w-xs bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl px-3 py-2.5 text-sm outline-none"
            >
              {repositories.map((repository) => (
                <option key={repository.name} value={repository.name}>
                  {repository.name}
                </option>
              ))}
            </select>

            {selectedRepository && (
              <button
                type="button"
                onClick={() => onOpenRepository(selectedRepository)}
                className="inline-flex gap-2 items-center rounded-xl bg-cyan-500 hover:bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-slate-950"
              >
                <span>View details</span>
                <ArrowRight size={16} />
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6 gap-5">
        <StatCard
          title="Risk score"
          value={score == null ? "Pending" : `${score}/100`}
          colorClass={scoreColor}
          icon={ShieldCheck}
        />
        <StatCard
          title="Repositories"
          value={stats.total}
          colorClass="text-cyan-400"
          icon={FolderGit2}
        />
        <StatCard
          title="Critical repos"
          value={stats.critical}
          colorClass="text-red-400"
          icon={AlertTriangle}
        />
        <StatCard
          title="Reachable risks"
          value={stats.critical}
          colorClass="text-yellow-400"
          icon={Radar}
        />
        <StatCard
          title="Healthy repos"
          value={stats.healthy}
          colorClass="text-green-400"
          icon={CheckCircle2}
        />
        <StatCard
          title="Open PRs"
          value={stats.pendingPrs}
          colorClass="text-purple-400"
          icon={GitPullRequest}
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 mt-8">
        <AgentPipeline />
        <RiskOverview />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 mt-6">
        <VulnerabilityTrend />
        <LiveActivity />
      </div>
    </AppShell>
  );
}