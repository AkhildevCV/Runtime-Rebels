import { useMemo, useState } from "react";
import { ChevronRight, GitBranch, Plus, Search, X } from "lucide-react";
import AppShell from "../components/AppShell";
import { Badge, Header, Table } from "../components/PageUi";

const emptyForm = { name: "", branch: "main" };

export default function Repositories({ onNavigate, repositories, setRepositories, onOpenRepository }) {
  const [query, setQuery] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [notice, setNotice] = useState("");

  const visibleRepositories = useMemo(() => repositories.filter((repository) => `${repository.name} ${repository.branch} ${repository.status}`.toLowerCase().includes(query.trim().toLowerCase())), [repositories, query]);
  const statusTone = (status) => status === "Healthy" ? "green" : status === "Critical" ? "red" : status === "Scanning" ? "cyan" : "amber";

  function openModal() { setForm(emptyForm); setIsModalOpen(true); }
  function addRepository(event) {
    event.preventDefault();
    const name = form.name.trim();
    if (!name) return;
    const repository = { name, branch: form.branch.trim() || "main", status: "Scanning", scan: "Just now", score: null };
    setRepositories((current) => [repository, ...current]);
    setNotice(`${name} was added and its first scan has started.`);
    setIsModalOpen(false);
  }

  return <AppShell activePage="Repositories" onNavigate={onNavigate}>
    <Header title="Repositories" description="Monitor the security posture of your connected codebases." action={<button type="button" onClick={openModal} className="inline-flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold px-4 py-2.5 rounded-xl text-sm transition-colors"><Plus size={16} /> Add repository</button>} />
    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-4 border border-green-500/30 bg-green-500/10 rounded-xl px-4 py-3 text-sm text-green-300"><span>{notice}</span><button type="button" onClick={() => setNotice("")} className="text-green-200 hover:text-white" aria-label="Dismiss message"><X size={16} /></button></div>}
    <label className="flex items-center gap-2 w-full sm:w-80 rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2.5 mb-5"><Search size={16} className="text-[var(--text-secondary)]" /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search repositories..." className="bg-transparent outline-none text-sm w-full placeholder:text-[var(--text-secondary)]" /></label>
    <Table headings={["Repository", "Branch", "Status", "Last scan", "Risk score", ""]}>{visibleRepositories.map((repository) => <tr key={repository.name} onClick={() => onOpenRepository(repository)} className="border-b border-[var(--border)] last:border-0 hover:bg-white/[.03] cursor-pointer transition-colors"><td className="px-5 py-4 font-medium"><span className="inline-flex gap-2 items-center"><GitBranch size={16} className="text-cyan-400" />{repository.name}</span></td><td className="px-5 py-4 text-[var(--text-secondary)]">{repository.branch}</td><td className="px-5 py-4"><Badge tone={statusTone(repository.status)}>{repository.status}</Badge></td><td className="px-5 py-4 text-[var(--text-secondary)]">{repository.scan}</td><td className={`px-5 py-4 font-semibold ${typeof repository.score === "number" && repository.score < 60 ? "text-red-400" : "text-green-400"}`}>{repository.score == null ? "Pending" : `${repository.score}/100`}</td><td className="px-5 py-4"><button type="button" onClick={(event) => { event.stopPropagation(); onOpenRepository(repository); }} className="text-cyan-300 hover:text-cyan-200" aria-label={`Open ${repository.name} details`}><ChevronRight size={18} /></button></td></tr>)}{visibleRepositories.length === 0 && <tr><td colSpan="6" className="px-5 py-12 text-center text-[var(--text-secondary)]">{repositories.length === 0 ? "No repositories are connected yet. Add a repository to start monitoring." : "No repositories match your search."}</td></tr>}</Table>
    {isModalOpen && <div role="dialog" aria-modal="true" aria-labelledby="add-repository-title" className="fixed inset-0 z-30 grid place-items-center bg-slate-950/75 backdrop-blur-sm p-4"><form onSubmit={addRepository} className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--card-bg)] shadow-2xl"><div className="flex items-start justify-between border-b border-[var(--border)] p-6"><div><h2 id="add-repository-title" className="text-lg font-semibold">Connect repository</h2><p className="text-sm text-[var(--text-secondary)] mt-1">Add a source repository to start security monitoring.</p></div><button type="button" onClick={() => setIsModalOpen(false)} className="text-[var(--text-secondary)] hover:text-white" aria-label="Close dialog"><X size={20} /></button></div><div className="p-6 space-y-5"><label className="block text-sm font-medium">Repository URL or name<input autoFocus required value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} placeholder="github.com/acme/payment-service" className="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2.5 text-sm outline-none focus:border-cyan-500" /></label><label className="block text-sm font-medium">Default branch<input value={form.branch} onChange={(event) => setForm((current) => ({ ...current, branch: event.target.value }))} placeholder="main" className="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2.5 text-sm outline-none focus:border-cyan-500" /></label></div><div className="flex justify-end gap-3 border-t border-[var(--border)] p-6"><button type="button" onClick={() => setIsModalOpen(false)} className="px-4 py-2.5 rounded-xl text-sm text-[var(--text-secondary)] hover:bg-white/5 hover:text-white">Cancel</button><button type="submit" className="px-4 py-2.5 rounded-xl text-sm font-semibold bg-cyan-500 hover:bg-cyan-400 text-slate-950">Connect and scan</button></div></form></div>}
  </AppShell>;
}
