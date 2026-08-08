import { useEffect, useState } from "react";
import { Bot, Check, Clock3, LoaderCircle, Play, RefreshCw, ShieldCheck, X } from "lucide-react";
import AppShell from "../components/AppShell";
import { Badge, Card, Header } from "../components/PageUi";

const initialAgents = [
  { name: "Repository Scanner", description: "Indexes source and manifests", status: "Completed", time: "2 min ago", icon: Check },
  { name: "Reachability Agent", description: "Tracing exploit paths", status: "Running", time: "Now", icon: RefreshCw },
  { name: "Patch Generator", description: "Drafting an axios update", status: "Queued", time: "—", icon: Clock3 },
  { name: "Security Auditor", description: "Validates generated changes", status: "Waiting", time: "—", icon: ShieldCheck },
];

export default function AiAgents({ onNavigate }) {
  const [agents, setAgents] = useState(initialAgents);
  const [currentStep, setCurrentStep] = useState(-1);
  const [notice, setNotice] = useState("");
  const isRunning = currentStep >= 0;

  useEffect(() => {
    if (currentStep < 0) return undefined;
    if (currentStep === agents.length) {
      setAgents((current) => current.map((agent) => ({ ...agent, status: "Completed", time: "Just now", icon: Check })));
      setNotice("Security run completed. All agent results are up to date.");
      setCurrentStep(-1);
      return undefined;
    }

    setAgents((current) => current.map((agent, index) => {
      if (index < currentStep) return { ...agent, status: "Completed", time: "Just now", icon: Check };
      if (index === currentStep) return { ...agent, status: "Running", time: "Now", icon: RefreshCw };
      return { ...agent, status: index === currentStep + 1 ? "Queued" : "Waiting", time: "—", icon: index === currentStep + 1 ? Clock3 : ShieldCheck };
    }));

    const timer = window.setTimeout(() => setCurrentStep((step) => step + 1), 1100);
    return () => window.clearTimeout(timer);
  }, [currentStep, agents.length]);

  function startSecurityRun() {
    if (isRunning) return;
    setNotice("Security run started. Agents are analyzing your supply chain.");
    setCurrentStep(0);
  }

  return <AppShell activePage="AI Agents" onNavigate={onNavigate}>
    <Header title="AI Agents" description="Autonomous agents working to secure your supply chain." action={<button type="button" disabled={isRunning} onClick={startSecurityRun} className="inline-flex gap-2 items-center bg-cyan-500 hover:bg-cyan-400 disabled:bg-cyan-500/50 disabled:cursor-not-allowed text-slate-950 font-semibold px-4 py-2.5 rounded-xl text-sm"><span>{isRunning ? <LoaderCircle size={16} className="animate-spin" /> : <Play size={16} />}</span>{isRunning ? "Security run in progress" : "Start security run"}</button>} />
    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-200"><span>{notice}</span><button type="button" onClick={() => setNotice("")} aria-label="Dismiss message"><X size={16} /></button></div>}
    <div className="grid lg:grid-cols-2 gap-5">{agents.map(({ name, description, status, time, icon: Icon }) => <Card className="p-6" key={name}><div className="flex justify-between"><div className="w-11 h-11 rounded-xl bg-cyan-500/10 grid place-items-center"><Bot className="text-cyan-400" size={21} /></div><Badge tone={status === "Completed" ? "green" : status === "Running" ? "cyan" : "gray"}>{status}</Badge></div><h3 className="font-semibold mt-5">{name}</h3><p className="text-sm text-[var(--text-secondary)] mt-1">{description}</p><div className="mt-5 pt-4 border-t border-[var(--border)] flex justify-between text-xs text-[var(--text-secondary)]"><span className="flex gap-2 items-center"><Icon size={14} className={status === "Running" ? "animate-spin" : ""} />{status}</span><span>{time}</span></div></Card>)}</div>
  </AppShell>;
}
