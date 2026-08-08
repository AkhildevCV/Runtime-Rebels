import { useState } from "react";
import { Check, Download, LoaderCircle, Package, ShieldAlert, X } from "lucide-react";
import AppShell from "../components/AppShell";
import { Badge, Card, Header, Table } from "../components/PageUi";

const components = [
  ["@nestjs/core", "10.3.2", "MIT", "Direct", "Clean"],
  ["axios", "0.21.1", "MIT", "Direct", "2 alerts"],
  ["lodash", "4.17.20", "MIT", "Transitive", "1 alert"],
  ["react", "18.3.1", "MIT", "Direct", "Clean"],
];

function buildSpdxDocument() {
  const createdAt = new Date().toISOString();
  return {
    SPDXID: "SPDXRef-DOCUMENT",
    spdxVersion: "SPDX-2.3",
    name: "sentinelchain-api-gateway-sbom",
    dataLicense: "CC0-1.0",
    documentNamespace: `https://sentinelchain.local/spdx/api-gateway/${Date.now()}`,
    creationInfo: {
      created: createdAt,
      creators: ["Tool: SentinelChain"],
    },
    packages: components.map(([name, version, license, relationship]) => ({
      SPDXID: `SPDXRef-Package-${name.replace(/[^a-zA-Z0-9]/g, "-")}`,
      name,
      versionInfo: version,
      downloadLocation: "NOASSERTION",
      filesAnalyzed: false,
      licenseConcluded: license,
      licenseDeclared: license,
      supplier: "NOASSERTION",
      externalRefs: [{ referenceCategory: "PACKAGE-MANAGER", referenceType: "purl", referenceLocator: `pkg:npm/${name.replace("@", "%40")}@${version}` }],
      comment: `${relationship} dependency`,
    })),
  };
}

export default function Sbom({ onNavigate }) {
  const [isExporting, setIsExporting] = useState(false);
  const [notice, setNotice] = useState("");

  function exportSpdx() {
    setIsExporting(true);
    try {
      const blob = new Blob([JSON.stringify(buildSpdxDocument(), null, 2)], { type: "application/spdx+json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "sentinelchain-api-gateway.spdx.json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setNotice("SPDX JSON file downloaded successfully.");
    } catch {
      setNotice("The SPDX export could not be created. Please try again.");
    } finally {
      setIsExporting(false);
    }
  }

  return <AppShell activePage="SBOM" onNavigate={onNavigate}>
    <Header title="Software Bill of Materials" description="A complete inventory of packages in sentinelchain/api-gateway." action={<button type="button" disabled={isExporting} onClick={exportSpdx} className="inline-flex gap-2 items-center border border-[var(--border)] px-4 py-2.5 rounded-xl text-sm hover:bg-white/5 disabled:opacity-60"><span>{isExporting ? <LoaderCircle className="animate-spin" size={16} /> : <Download size={16} />}</span>{isExporting ? "Preparing export..." : "Export SPDX"}</button>} />
    {notice && <div role="status" className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-200"><span className="inline-flex items-center gap-2"><Check size={16} />{notice}</span><button type="button" onClick={() => setNotice("")} aria-label="Dismiss message"><X size={16} /></button></div>}
    <div className="grid md:grid-cols-3 gap-5 mb-6">{[["248", "Components", Package], ["12", "Licenses", Package], ["3", "Known vulnerabilities", ShieldAlert]].map(([value, label, Icon]) => <Card className="p-5" key={label}><Icon size={20} className="text-cyan-400 mb-3" /><p className="text-3xl font-semibold">{value}</p><p className="text-sm text-[var(--text-secondary)] mt-1">{label}</p></Card>)}</div>
    <Table headings={["Component", "Version", "License", "Relationship", "Security"]}>{components.map(([name, version, license, relation, health]) => <tr key={name} className="border-b border-[var(--border)] last:border-0"><td className="px-5 py-4 font-medium">{name}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{version}</td><td className="px-5 py-4">{license}</td><td className="px-5 py-4 text-[var(--text-secondary)]">{relation}</td><td className="px-5 py-4"><Badge tone={health === "Clean" ? "green" : "red"}>{health}</Badge></td></tr>)}</Table>
  </AppShell>;
}
