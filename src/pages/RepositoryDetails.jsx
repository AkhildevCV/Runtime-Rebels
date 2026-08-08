import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, Clock3, FileCode2, GitBranch, LoaderCircle, ShieldAlert, ShieldCheck } from "lucide-react";
import AppShell from "../components/AppShell";
import { Badge, Card, Header, Table } from "../components/PageUi";

const findings = [{ id: "CVE-2024-3121", package: "lodash@4.17.20", severity: "Critical", reachability: "Reachable", fix: "Upgrade to 4.17.21" }, { id: "CVE-2023-45857", package: "axios@0.21.1", severity: "High", reachability: "Reachable", fix: "Upgrade to 1.7.4" }, { id: "CVE-2024-22262", package: "spring-web@5.3.30", severity: "High", reachability: "Not reachable", fix: "Upgrade to 5.3.35" }];
const dependencies = [["axios", "0.21.1", "Direct", "2 findings"], ["lodash", "4.17.20", "Transitive", "1 finding"], ["react", "18.3.1", "Direct", "Clean"]];

export default function RepositoryDetails({ repository, onNavigate, onBack, onScanComplete }) {
  const [isScanning, setIsScanning] = useState(false);
  const [lastScan, setLastScan] = useState(repository.scan);
  const [score, setScore] = useState(repository.score);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!isScanning) return undefined;
    const timer = window.setTimeout(() => {
      const nextScore = score == null ? 74 : score;
      const nextStatus = nextScore < 60 ? "Critical" : nextScore < 70 ? "At risk" : "Healthy";
      setIsScanning(false);
      setLastScan("Just now");
      setScore(nextScore);
      onScanComplete({ scan: "Just now", score: nextScore, status: nextStatus });
      setNotice("Security scan completed. Your latest results are now shown below.");
    }, 1800);
    return () => window.clearTimeout(timer);
  }, [isScanning, score, onScanComplete]);

  function startScan() { setNotice("Security scan started. This may take a moment."); setIsScanning(true); }
  const isPending = score == null;
  const riskTone = isPending ? "cyan" : score < 60 ? "red" : score < 70 ? "amber" : "green";

  return <AppShell activePage="Repositories" onNavigate={onNavigate}>
    <button type="button" onClick={onBack} className="inline-flex items-center gap-2 mb-6 text-sm text-[var(--text-secondary)] hover:text-white"><ArrowLeft size={16} /> Back to repositories</button>
    <Header title={repository.name} description={`Branch: ${repository.branch} - Last scan: ${lastScan}`} action={<button type="button" disabled={isScanning} onClick={startScan} className="inline-flex gap-2 items-center bg-cyan-500 hover:bg-cyan-400 disabled:bg-cyan-500/50 disabled:cursor-not-allowed text-slate-950 font-semibold px-4 py-2.5 rounded-xl text-sm transition-colors">{isScanning ? <LoaderCircle size={16} className="animate-spin" /> : <GitBranch size={16} />}{isScanning ? "Scanning..." : "Scan now"}</button>} />
    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-4 border border-cyan-500/30 bg-cyan-500/10 rounded-xl px-4 py-3 text-sm text-cyan-200"><span>{notice}</span><button type="button" onClick={() => setNotice("")} className="text-cyan-200 hover:text-white" aria-label="Dismiss message">x</button></div>}
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-5 mb-7"><Metric title="Risk score" value={isPending ? "Pending" : `${score}/100`} icon={ShieldCheck} tone={riskTone} /><Metric title="Open findings" value={isPending ? "0" : "3"} icon={ShieldAlert} tone={isPending ? "cyan" : "red"} /><Metric title="Components" value={isPending ? "-" : "248"} icon={FileCode2} tone="cyan" /><Metric title="Latest scan" value={lastScan} icon={Clock3} tone="green" /></div>
    {isScanning || isPending ? <Card className="p-8 text-center"><LoaderCircle className="mx-auto text-cyan-400 animate-spin" size={26} /><h2 className="font-semibold mt-4">{isScanning ? "Security scan in progress" : "Initial scan is waiting"}</h2><p className="text-sm text-[var(--text-secondary)] mt-2">{isScanning ? "Analyzing dependencies, vulnerabilities, and reachability." : "Click Scan now to generate the first results."}</p></Card> : <Results />}
  </AppShell>;
}

function Results() { return <><div className="grid grid-cols-1 xl:grid-cols-5 gap-6"><Card className="p-6 xl:col-span-2"><h2 className="font-semibold">Security posture</h2><div className="mt-6 space-y-4"><Posture label="Reachable critical findings" value="1" tone="text-red-400" /><Posture label="High severity findings" value="2" tone="text-amber-300" /><Posture label="Automated fixes available" value="2" tone="text-green-400" /></div></Card><Card className="p-6 xl:col-span-3"><h2 className="font-semibold">Recent scan history</h2><div className="mt-5 space-y-4">{[["Security scan completed", "Just now", CheckCircle2, "text-green-400"], ["SBOM regenerated", "Just now", FileCode2, "text-cyan-400"], ["Reachability analysis complete", "Just now", ShieldCheck, "text-purple-400"]].map(([title, time, Icon, color]) => <div key={title} className="flex items-center gap-3"><Icon size={17} className={color} /><div className="flex-1"><p className="text-sm">{title}</p><p className="text-xs text-[var(--text-secondary)] mt-0.5">{time}</p></div></div>)}</div></Card></div><h2 className="font-semibold text-lg mt-8 mb-4">Vulnerability findings</h2><Table headings={["CVE", "Component", "Severity", "Reachability", "Recommended fix"]}>{findings.map((finding) => <tr key={finding.id} className="border-b border-[var(--border)] last:border-0"><td className="px-5 py-4 text-cyan-300 font-medium">{finding.id}</td><td className="px-5 py-4">{finding.package}</td><td className="px-5 py-4"><Badge tone={finding.severity === "Critical" ? "red" : "amber"}>{finding.severity}</Badge></td><td className="px-5 py-4"><Badge tone={finding.reachability === "Reachable" ? "red" : "gray"}>{finding.reachability}</Badge></td><td className="px-5 py-4 text-[var(--text-secondary)]">{finding.fix}</td></tr>)}</Table><h2 className="font-semibold text-lg mt-8 mb-4">Dependency inventory</h2><Table headings={["Component", "Version", "Relationship", "Security"]}>{dependencies.map(([name, version, relationship, security]) => <tr key={name} className="border-b border-[var(--border)] last:border-0"><td className="px-5 py-4 font-medium">{name}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{version}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{relationship}</td><td className="px-5 py-4"><Badge tone={security === "Clean" ? "green" : "red"}>{security}</Badge></td></tr>)}</Table></>; }
function Metric({ title, value, icon: Icon, tone }) { const colors = { cyan: "text-cyan-400", green: "text-green-400", red: "text-red-400", amber: "text-amber-300" }; return <Card className="p-5"><Icon size={19} className={colors[tone]} /><p className="text-2xl font-semibold mt-4">{value}</p><p className="text-sm text-[var(--text-secondary)] mt-1">{title}</p></Card>; }
function Posture({ label, value, tone }) { return <div className="flex justify-between items-center border-b border-[var(--border)] pb-4 last:border-0 last:pb-0"><span className="text-sm text-[var(--text-secondary)]">{label}</span><span className={`font-semibold ${tone}`}>{value}</span></div>; }
