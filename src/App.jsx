import { useEffect, useState } from "react";
import { Toaster } from "react-hot-toast";
import Dashboard from "./pages/Dashboard";
import Repositories from "./pages/Repositories";
import RepositoryDetails from "./pages/RepositoryDetails";
import Sbom from "./pages/Sbom";
import DependencyGraph from "./pages/DependencyGraph";
import Vulnerabilities from "./pages/Vulnerabilities";
import AiAgents from "./pages/AiAgents";
import PullRequests from "./pages/PullRequests";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import { initialRepositories } from "./data/repositories";
import ErrorBoundary from "./components/ErrorBoundary";

const REPOSITORY_STORAGE_KEY = "sentinelchain.repositories.v1";
const PR_STORAGE_KEY = "sentinelchain.pullRequests.v1";
const initialPullRequests = [{ number: "#42", title: "fix: upgrade axios to 1.7.4", author: "Patch Generator", status: "Open", time: "6 min ago" }, { number: "#41", title: "chore: pin lodash to 4.17.21", author: "Patch Generator", status: "Awaiting review", time: "22 min ago" }, { number: "#38", title: "fix: restrict actuator endpoints", author: "Security Auditor", status: "Merged", time: "Yesterday" }];
const pages = { Dashboard, Repositories, SBOM: Sbom, "Dependency Graph": DependencyGraph, Vulnerabilities, "AI Agents": AiAgents, "Pull Requests": PullRequests, Reports, Settings };

function loadStorage(key, fallback) { try { const saved = window.localStorage.getItem(key); return saved ? JSON.parse(saved) : fallback; } catch { return fallback; } }

function SentinelApp() {
  const [route, setRoute] = useState({ page: "Dashboard", repositoryName: null });
  const [isLoading, setIsLoading] = useState(true);
  const [repositories, setRepositories] = useState(() => loadStorage(REPOSITORY_STORAGE_KEY, initialRepositories));
  const [pullRequests, setPullRequests] = useState(() => loadStorage(PR_STORAGE_KEY, initialPullRequests));

  useEffect(() => { window.localStorage.setItem(REPOSITORY_STORAGE_KEY, JSON.stringify(repositories)); }, [repositories]);
  useEffect(() => { window.localStorage.setItem(PR_STORAGE_KEY, JSON.stringify(pullRequests)); }, [pullRequests]);
  useEffect(() => { const timer = window.setTimeout(() => setIsLoading(false), 350); return () => window.clearTimeout(timer); }, []);

  const navigate = (page) => setRoute({ page, repositoryName: null });
  const openRepository = (repository) => setRoute({ page: "Repository Details", repositoryName: repository.name });
  const updateRepository = (name, changes) => setRepositories((current) => current.map((repository) => repository.name === name ? { ...repository, ...changes } : repository));
  const createPullRequest = (finding) => {
    setPullRequests((current) => [{ number: `#${43 + current.length}`, title: `fix: upgrade ${finding.package} to ${finding.recommendedVersion}`, author: "Patch Generator", status: "Open", time: "Just now", findingId: finding.id }, ...current]);
    navigate("Pull Requests");
  };

  if (isLoading) return <LoadingScreen />;

  if (route.page === "Repository Details") {
    const repository = repositories.find((item) => item.name === route.repositoryName);
    if (repository) return <RepositoryDetails repository={repository} onNavigate={navigate} onBack={() => navigate("Repositories")} onScanComplete={(changes) => updateRepository(repository.name, changes)} />;
    return <Repositories onNavigate={navigate} repositories={repositories} setRepositories={setRepositories} onOpenRepository={openRepository} />;
  }

  const Page = pages[route.page] || Dashboard;
  return <Page onNavigate={navigate} repositories={repositories} setRepositories={setRepositories} onOpenRepository={openRepository} pullRequests={pullRequests} onCreatePullRequest={createPullRequest} />;
}

function LoadingScreen() { return <main className="min-h-screen bg-[var(--bg-primary)] p-6 md:p-10"><div className="mx-auto max-w-6xl animate-pulse"><div className="h-12 w-64 rounded-xl bg-white/10" /><div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-3"><div className="h-36 rounded-2xl bg-white/10" /><div className="h-36 rounded-2xl bg-white/10" /><div className="h-36 rounded-2xl bg-white/10" /></div><div className="mt-6 h-80 rounded-2xl bg-white/10" /></div><span className="sr-only">Loading SentinelChain workspace</span></main>; }

export default function App() { return <ErrorBoundary><SentinelApp /><Toaster position="bottom-right" toastOptions={{ style: { background: "#111827", color: "#fff", border: "1px solid #334155" } }} /></ErrorBoundary>; }
