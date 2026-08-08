from __future__ import annotations

import urllib.error
import urllib.request
import json
from typing import Any, Optional

try:
    from backend.app.state.models import (
        Dependency,
        Vulnerability,
    )
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        Vulnerability,
    )


class OSVClient:
    """
    Client for the OSV.dev vulnerability API.

    https://osv.dev/
    """

    API_URL = "https://api.osv.dev/v1/query"

    def __init__(
        self,
        timeout: int = 15,
    ):
        self.timeout = timeout

    # ========================================================
    # Public API
    # ========================================================

    def query_dependency(
        self,
        dependency: Dependency,
    ) -> list[Vulnerability]:

        ecosystem = self._normalize_ecosystem(
            dependency.ecosystem
        )

        payload: dict[str, Any] = {
            "package": {
                "name": dependency.name,
                "ecosystem": ecosystem,
            }
        }

        if dependency.version:
            payload["version"] = dependency.version

        data = self._post_json(
            self.API_URL,
            payload,
        )

        if not data:
            return []

        vulnerabilities = []

        for entry in data.get(
            "vulns",
            [],
        ):
            vulnerability = self._parse_vulnerability(
                entry,
                dependency,
            )

            if vulnerability:
                vulnerabilities.append(
                    vulnerability
                )

        return vulnerabilities

    def scan(
        self,
        dependencies: list[Dependency],
    ) -> tuple[list[Vulnerability], list[str]]:

        vulnerabilities: list[Vulnerability] = []

        warnings: list[str] = []

        for dependency in dependencies:

            try:
                results = self.query_dependency(
                    dependency
                )

                vulnerabilities.extend(results)

            except Exception as exc:

                warnings.append(
                    f"OSV lookup failed for "
                    f"{dependency.name}: {exc}"
                )

        return (
            self._deduplicate(vulnerabilities),
            warnings,
        )

    # ========================================================
    # Parsing
    # ========================================================

    def _parse_vulnerability(
        self,
        data: dict[str, Any],
        dependency: Dependency,
    ) -> Optional[Vulnerability]:

        vuln_id = data.get("id")

        if not vuln_id:
            return None

        aliases = data.get(
            "aliases",
            [],
        )

        cve_id = None
        advisory_id = vuln_id

        for alias in aliases:

            if alias.startswith("CVE-"):
                cve_id = alias
                break

        if not cve_id and vuln_id.startswith("CVE-"):
            cve_id = vuln_id

        summary = data.get("summary")

        severity = self._extract_severity(
            data
        )

        cvss_score = self._extract_cvss(
            data
        )

        patched_version = self._extract_fixed_version(
            data
        )

        affected_ranges = (
            self._extract_ranges(data)
        )

        references = [
            reference.get("url")
            for reference in data.get(
                "references",
                [],
            )
            if reference.get("url")
        ]

        return Vulnerability(
            cve_id=cve_id,
            advisory_id=advisory_id,
            package_name=dependency.name,
            current_version=dependency.version,
            patched_version=patched_version,
            severity=severity,
            cvss_score=cvss_score,
            epss_score=None,
            summary=summary,
            source="OSV",
            aliases=aliases,
            references=references,
            affected_ranges=affected_ranges,
        )

    # ========================================================
    # Severity
    # ========================================================

    def _extract_severity(
        self,
        data: dict[str, Any],
    ) -> str:

        database_specific = data.get(
            "database_specific",
            {},
        )

        severity = database_specific.get(
            "severity"
        )

        if severity:
            severity = str(
                severity
            ).upper()

            if severity in {
                "CRITICAL",
                "HIGH",
                "MEDIUM",
                "LOW",
            }:
                return severity

        for item in data.get(
            "severity",
            [],
        ):

            score = item.get("score")

            if isinstance(score, str):

                if "10.0" in score:
                    return "CRITICAL"

                try:
                    numeric = float(
                        score.split("/")[-1]
                    )

                    if numeric >= 9.0:
                        return "CRITICAL"

                    if numeric >= 7.0:
                        return "HIGH"

                    if numeric >= 4.0:
                        return "MEDIUM"

                    return "LOW"

                except ValueError:
                    pass

        return "UNKNOWN"

    def _extract_cvss(
        self,
        data: dict[str, Any],
    ) -> Optional[float]:

        for item in data.get(
            "severity",
            [],
        ):

            score = item.get("score")

            if not isinstance(score, str):
                continue

            try:
                numeric = float(
                    score.split("/")[-1]
                )

                if 0 <= numeric <= 10:
                    return numeric

            except ValueError:
                continue

        return None

    # ========================================================
    # Fixed version
    # ========================================================

    def _extract_fixed_version(
        self,
        data: dict[str, Any],
    ) -> Optional[str]:

        versions: list[str] = []

        for affected in data.get(
            "affected",
            [],
        ):

            for range_data in affected.get(
                "ranges",
                [],
            ):

                for event in range_data.get(
                    "events",
                    [],
                ):

                    fixed = event.get(
                        "fixed"
                    )

                    if fixed:
                        versions.append(
                            fixed
                        )

        if versions:
            return versions[0]

        return None

    def _extract_ranges(
        self,
        data: dict[str, Any],
    ) -> list[str]:

        ranges: list[str] = []

        for affected in data.get(
            "affected",
            [],
        ):

            for range_data in affected.get(
                "ranges",
                [],
            ):

                events = range_data.get(
                    "events",
                    [],
                )

                for event in events:

                    if "introduced" in event:
                        ranges.append(
                            f"introduced:"
                            f"{event['introduced']}"
                        )

                    if "fixed" in event:
                        ranges.append(
                            f"fixed:"
                            f"{event['fixed']}"
                        )

        return ranges

    # ========================================================
    # HTTP
    # ========================================================

    def _post_json(
        self,
        url: str,
        payload: dict[str, Any],
    ) -> Optional[dict[str, Any]]:

        body = json.dumps(
            payload
        ).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "User-Agent": "AegisChain/1.0",
            },
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                raw = response.read()

                return json.loads(
                    raw.decode("utf-8")
                )

        except urllib.error.HTTPError as exc:

            if exc.code == 404:
                return None

            raise RuntimeError(
                f"OSV API HTTP error: {exc.code}"
            ) from exc

        except urllib.error.URLError as exc:

            raise RuntimeError(
                f"OSV API connection error: {exc}"
            ) from exc

    # ========================================================
    # Ecosystems
    # ========================================================

    def _normalize_ecosystem(
        self,
        ecosystem: str,
    ) -> str:

        mapping = {
            "PyPI": "PyPI",
            "Python": "PyPI",
            "npm": "npm",
            "Node": "npm",
            "crates.io": "crates.io",
            "Rust": "crates.io",
            "Go": "Go",
            "Maven": "Maven",
        }

        return mapping.get(
            ecosystem,
            ecosystem,
        )

    # ========================================================
    # Deduplication
    # ========================================================

    def _deduplicate(
        self,
        vulnerabilities: list[Vulnerability],
    ) -> list[Vulnerability]:

        seen: set[
            tuple[str, str, Optional[str]]
        ] = set()

        result: list[Vulnerability] = []

        for vulnerability in vulnerabilities:

            key = (
                vulnerability.package_name,
                vulnerability.advisory_id or "",
                vulnerability.current_version,
            )

            if key in seen:
                continue

            seen.add(key)
            result.append(vulnerability)

        return result