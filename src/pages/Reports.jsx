import { useState } from "react";
import { Check, Download, FileCode2, FileText, LoaderCircle, ShieldCheck, Sparkles, X } from "lucide-react";
import AppShell from "../components/AppShell";
import { Card, Header, Table } from "../components/PageUi";

const initialReports = [
  { name: "Weekly security posture", format: "PDF", date: "Aug 8, 2026", size: "2.4 MB", kind: "posture" },
  { name: "SBOM - api-gateway", format: "SPDX JSON", date: "Aug 8, 2026", size: "189 KB", kind: "sbom" },
  { name: "Executive risk summary", format: "PDF", date: "Aug 1, 2026", size: "1.1 MB", kind: "executive" },
  { name: "Vulnerability export", format: "CSV", date: "Jul 31, 2026", size: "42 KB", kind: "vulnerabilities" },
];

function downloadFile(content, filename, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function makePdf(title, lines) {
  const escape = (value) => value.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
  const text = [`BT`, `/F1 18 Tf`, `72 740 Td`, `(${escape(title)}) Tj`, `/F1 11 Tf`, `0 -32 Td`, ...lines.flatMap((line) => [`(${escape(line)}) Tj`, `0 -18 Td`]), `ET`].join("\n");
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
    `<< /Length ${text.length} >>\nstream\n${text}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((object, index) => { offsets.push(pdf.length); pdf += `${index + 1} 0 obj\n${object}\nendobj\n`; });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets.slice(1).map((offset) => `${String(offset).padStart(10, "0")} 00000 n `).join("\n")}\ntrailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return pdf;
}

function contentFor(report) {
  const stamp = new Date().toLocaleString();
  if (report.kind === "sbom") return { name: "sentinelchain-api-gateway.spdx.json", type: "application/spdx+json", content: JSON.stringify({ SPDXID: "SPDXRef-DOCUMENT", spdxVersion: "SPDX-2.3", name: "sentinelchain-api-gateway-sbom", dataLicense: "CC0-1.0", creationInfo: { created: new Date().toISOString(), creators: ["Tool: SentinelChain"] }, packages: [{ SPDXID: "SPDXRef-Package-axios", name: "axios", versionInfo: "0.21.1", licenseConcluded: "MIT", downloadLocation: "NOASSERTION" }, { SPDXID: "SPDXRef-Package-lodash", name: "lodash", versionInfo: "4.17.20", licenseConcluded: "MIT", downloadLocation: "NOASSERTION" }] }, null, 2) };
  if (report.kind === "vulnerabilities") return { name: "sentinelchain-vulnerabilities.csv", type: "text/csv;charset=utf-8", content: "CVE,Package,Version,Severity,Reachability,Recommended version\nCVE-2024-3121,lodash,4.17.20,Critical,Reachable,4.17.21\nCVE-2023-45857,axios,0.21.1,High,Reachable,1.7.4\n" };
  const lines = report.kind === "executive" ? ["Generated: " + stamp, "Overall risk: Moderate", "Critical findings: 4", "Recommended action: Prioritize reachable vulnerabilities."] : ["Generated: " + stamp, "Repository: sentinelchain/api-gateway", "Security score: 78 / 100", "Components monitored: 248", "Known vulnerabilities: 3", "Status: Active monitoring enabled"];
  return { name: `${report.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.pdf`, type: "application/pdf", content: makePdf(report.name, lines) };
}

export default function Reports({ onNavigate }) {
  const [reports, setReports] = useState(initialReports);
  const [isCreating, setIsCreating] = useState(false);
  const [notice, setNotice] = useState("");
  function downloadReport(report) { const file = contentFor(report); downloadFile(file.content, file.name, file.type); setNotice(`${report.name} downloaded.`); }
  function createReport() { setIsCreating(true); window.setTimeout(() => { const report = { name: "Custom security posture", format: "PDF", date: new Date().toLocaleDateString(), size: "Generated now", kind: "posture" }; setReports((current) => [report, ...current]); downloadReport(report); setIsCreating(false); setNotice("New security report created and downloaded."); }, 650); }
  return <AppShell activePage="Reports" onNavigate={onNavigate}>
    <Header title="Reports" description="Export audit-ready security and compliance evidence." action={<button type="button" onClick={createReport} disabled={isCreating} className="inline-flex gap-2 items-center bg-cyan-500 hover:bg-cyan-400 disabled:bg-cyan-500/50 text-slate-950 font-semibold px-4 py-2.5 rounded-xl text-sm"><span>{isCreating ? <LoaderCircle size={16} className="animate-spin" /> : <Sparkles size={16} />}</span>{isCreating ? "Creating report..." : "Create report"}</button>} />
    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-200"><span className="inline-flex items-center gap-2"><Check size={16} />{notice}</span><button type="button" onClick={() => setNotice("")} aria-label="Dismiss message"><X size={16} /></button></div>}
    <div className="grid md:grid-cols-3 gap-5 mb-6">{[["Security posture", "A summary for leadership", ShieldCheck], ["Compliance evidence", "SBOM and license data", FileText], ["Vulnerability report", "Detailed CVE findings", FileCode2]].map(([title, text, Icon]) => <Card className="p-5" key={title}><Icon className="text-cyan-400" size={21} /><h3 className="font-medium mt-4">{title}</h3><p className="text-sm text-[var(--text-secondary)] mt-1">{text}</p></Card>)}</div>
    <Table headings={["Report", "Format", "Created", "Size", ""]}>{reports.map((report) => <tr key={`${report.name}-${report.date}`} className="border-b border-[var(--border)] last:border-0"><td className="px-5 py-4 font-medium">{report.name}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{report.format}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{report.date}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{report.size}</td><td className="px-5 py-4"><button type="button" onClick={() => downloadReport(report)} className="rounded-lg p-1 text-cyan-300 hover:bg-cyan-500/10 hover:text-cyan-200" aria-label={`Download ${report.name}`}><Download size={17} /></button></td></tr>)}</Table>
  </AppShell>;
}
