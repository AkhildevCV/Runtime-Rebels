"""
AegisChain - License Compliance Agent

Responsibilities:
    - Identify dependency licenses
    - Detect problematic / unknown licenses
    - Produce compliance warnings
    - Feed license information into risk assessment

This first implementation obtains licenses from local metadata
where available.

Future version:
    - ClearlyDefined
    - deps.dev
    - package registry metadata
    - SPDX normalization
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

try:
    from backend.app.state.models import Dependency
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import Dependency
    from app.state.state import AegisState

load_dotenv()


# ---------------------------------------------------------------------------
# License policy
# ---------------------------------------------------------------------------

PERMISSIVE_LICENSES = {
    "MIT",
    "ISC",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "Apache-2.0",
    "0BSD",
    "Unlicense",
    "CC0-1.0",
}

COPYLEFT_LICENSES = {
    "GPL-2.0",
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "GPL-3.0",
    "GPL-3.0-only",
    "GPL-3.0-or-later",
    "AGPL-3.0",
    "AGPL-3.0-only",
    "AGPL-3.0-or-later",
    "LGPL-2.1",
    "LGPL-3.0",
    "MPL-2.0",
}

UNKNOWN_LICENSES = {
    "",
    "UNKNOWN",
    "NONE",
    "PROPRIETARY",
}


# ---------------------------------------------------------------------------
# SPDX normalization
# ---------------------------------------------------------------------------

def normalize_license(
    license_name: str | None,
) -> str | None:

    if not license_name:
        return None

    value = license_name.strip()

    aliases = {
        "Apache License 2.0": "Apache-2.0",
        "Apache 2": "Apache-2.0",
        "MIT License": "MIT",
        "BSD License": "BSD-3-Clause",
        "BSD 3-Clause": "BSD-3-Clause",
        "BSD 2-Clause": "BSD-2-Clause",
        "GPLv3": "GPL-3.0",
        "GPLv2": "GPL-2.0",
        "AGPLv3": "AGPL-3.0",
    }

    return aliases.get(
        value,
        value,
    )


# ---------------------------------------------------------------------------
# package.json license
# ---------------------------------------------------------------------------

def _get_npm_license(
    package_json: Path,
    package_name: str,
) -> str | None:

    try:

        data = json.loads(
            package_json.read_text(
                encoding="utf-8"
            )
        )

    except (
        OSError,
        json.JSONDecodeError,
    ):

        return None

    # Root package metadata is not enough for arbitrary
    # dependencies, but can be useful for the project itself.
    if package_name == data.get("name"):

        license_data = data.get(
            "license"
        )

        if isinstance(
            license_data,
            str,
        ):
            return normalize_license(
                license_data
            )

    return None


# ---------------------------------------------------------------------------
# Registry metadata fallback
# ---------------------------------------------------------------------------

def _query_pypi_license(
    package_name: str,
) -> str | None:

    try:

        response = requests.get(
            f"https://pypi.org/pypi/{package_name}/json",
            timeout=10,
        )

        if response.status_code != 200:
            return None

        data = response.json()

        info = data.get(
            "info",
            {},
        )

        license_name = info.get(
            "license"
        )

        if isinstance(
            license_name,
            str,
        ) and license_name.strip():

            return normalize_license(
                license_name
            )

        license_expression = info.get(
            "license_expression"
        )
        if isinstance(
            license_expression,
            str,
        ) and license_expression.strip():

            expression = license_expression.strip()
            if "AND" in expression:
                for token in expression.split("AND"):
                    token = token.strip()
                    if token:
                        resolved = normalize_license(token)
                        if resolved:
                            return resolved
            if "OR" in expression:
                for token in expression.split("OR"):
                    token = token.strip()
                    if token:
                        resolved = normalize_license(token)
                        if resolved:
                            return resolved

            return normalize_license(
                expression
            )

        classifiers = info.get(
            "classifiers",
            [],
        )
        if isinstance(classifiers, list):
            for classifier in classifiers:
                if isinstance(classifier, str):
                    classifier = classifier.strip()
                    if classifier.lower().startswith("license ::"):
                        suffix = classifier.split("::")[-1].strip()
                        if suffix:
                            resolved = normalize_license(suffix)
                            if resolved:
                                return resolved

    except Exception:
        return None

    return None


def _query_npm_license(
    package_name: str,
) -> str | None:

    try:

        response = requests.get(
            f"https://registry.npmjs.org/{package_name}",
            timeout=10,
        )

        if response.status_code != 200:
            return None

        data = response.json()

        license_value = data.get("license")

        if isinstance(license_value, str):
            return normalize_license(license_value)

        if isinstance(license_value, dict):
            license_type = license_value.get("type")
            if isinstance(license_type, str):
                return normalize_license(license_type)

        licenses_value = data.get("licenses")
        if isinstance(licenses_value, list):
            for item in licenses_value:
                if isinstance(item, dict):
                    license_type = item.get("type")
                    if isinstance(license_type, str):
                        return normalize_license(license_type)

    except Exception:
        return None

    return None


def _query_maven_central_license(
    package_name: str,
) -> str | None:

    try:

        # Maven package names are commonly a group/artifact pair that a full
        # resolver would need to decompose from the dependency string. Keep this
        # best-effort and derive the artifact name from the common maven-style
        # string pattern; if that cannot be resolved, the fallback is simply None.
        if ":" not in package_name:
            return None

        parts = package_name.split(":", 1)
        group_id = parts[0]
        artifact_id = parts[1]

        group_path = group_id.replace('.', '/')
        base_url = (
            f"https://repo1.maven.org/maven2/"
            f"{group_path}/"
            f"{artifact_id}/"
        )

        metadata_url = f"{base_url}maven-metadata.xml"
        metadata_response = requests.get(
            metadata_url,
            timeout=10,
        )

        if metadata_response.status_code != 200:
            return None

        metadata = metadata_response.text
        version_match = re.search(
            r"<latest>([^<]+)</latest>",
            metadata,
        )

        if not version_match:
            return None

        version = version_match.group(1)
        pom_url = (
            f"{base_url}{version}/"
            f"{artifact_id}-{version}.pom"
        )

        pom_response = requests.get(
            pom_url,
            timeout=10,
        )

        if pom_response.status_code != 200:
            return None

        pom_text = pom_response.text
        license_matches = re.findall(
            r"<license>\s*<name>([^<]+)</name>\s*</license>",
            pom_text,
            re.IGNORECASE,
        )
        if license_matches:
            return normalize_license(license_matches[0])

    except Exception:
        return None

    return None


def _query_web_license(
    package_name: str,
) -> str | None:

    try:

        search_url = (
            "https://api.duckduckgo.com/"
            "?q="
            f"{package_name} license SPDX"
            "&format=json"
            "&no_redirect=1"
            "&no_html=1"
        )
        response = requests.get(
            search_url,
            timeout=10,
        )

        if response.status_code != 200:
            return None

        data = response.json()
        abstract = data.get("Abstract") or data.get("AbstractText")
        if not isinstance(abstract, str) or not abstract.strip():
            return None

        # Inquire for SPDX-like names in the abstract text from DDG.
        matches = re.findall(
            r"\b(?:MIT|MIT License|Apache-2\.0|Apache License 2\.0|BSD-3-Clause|BSD-2-Clause|GPL-3\.0|GPL-2\.0|AGPL-3\.0|LGPL-3\.0|MPL-2\.0|ISC|Unlicense|0BSD|CC0-1\.0|BSD License|GPLv3|GPLv2)\b",
            abstract,
            flags=re.IGNORECASE,
        )
        if matches:
            candidate = matches[0]
            return normalize_license(candidate)

    except Exception:
        return None

    return None


def _query_ai_license(
    package_name: str,
    ecosystem: str,
    version: str | None = None,
) -> str | None:

    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("AEGIS_AI_MODEL", "gemini-3.6-flash")

    if not api_key:
        return None

    try:

        from google import genai

        client = genai.Client(api_key=api_key)

        prompt = (
            "You are a license resolution assistant. "
            "Return only a single SPDX-style license identifier "
            "or the literal token UNKNOWN. Do not invent details. "
            "If you are unsure, return UNKNOWN. "
            f"Package: {package_name} "
            f"Ecosystem: {ecosystem} "
            f"Version: {version or 'unknown'}"
        )

        generated = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )

        response_text = getattr(generated, "text", "")
        if not response_text:
            return None

        candidate = re.search(
            r"([A-Za-z0-9.+-]+)",
            response_text.strip(),
        )
        if not candidate:
            return None

        normalized = normalize_license(candidate.group(1))
        if normalized:
            return normalized

    except Exception:
        return None

    return None


def _query_registry_license(
    dependency: Dependency,
) -> str | None:

    ecosystem = (dependency.ecosystem or "").lower()
    name = dependency.name

    if ecosystem in {"pypi", "python"}:
        return _query_pypi_license(name)

    if ecosystem in {"npm", "node", "javascript", "package-json"}:
        return _query_npm_license(name)

    if ecosystem in {"maven", "java", "gradle"}:
        return _query_maven_central_license(name)

    return None


# ---------------------------------------------------------------------------
# License analysis
# ---------------------------------------------------------------------------

def _classify_license(
    license_name: str | None,
) -> str:

    normalized = normalize_license(
        license_name
    )

    if normalized is None:
        return "UNKNOWN"

    if normalized in PERMISSIVE_LICENSES:
        return "PERMISSIVE"

    if normalized in COPYLEFT_LICENSES:
        return "COPYLEFT"

    if normalized in UNKNOWN_LICENSES:
        return "UNKNOWN"

    return "OTHER"


def analyze_license(
    dependency: Dependency,
) -> tuple[str | None, str, str]:

    license_name = normalize_license(
        dependency.license
    )

    classification = _classify_license(
        license_name
    )

    if classification == "UNKNOWN":

        message = (
            f"License for dependency "
            f"'{dependency.name}' is unknown."
        )

    elif classification == "COPYLEFT":

        message = (
            f"Dependency '{dependency.name}' "
            f"uses copyleft license "
            f"'{license_name}'. Review project "
            f"distribution obligations."
        )

    else:

        message = (
            f"Dependency '{dependency.name}' "
            f"uses license '{license_name}'."
        )

    return (
        license_name,
        classification,
        message,
    )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def license_agent(
    state: AegisState,
) -> dict[str, Any]:

    dependencies = state.get(
        "dependencies",
        [],
    )

    warnings: list[str] = []

    unknown_count = 0
    copyleft_count = 0

    updated_dependencies: list[Dependency] = []

    for dependency in dependencies:

        license_name, classification, message = (
            analyze_license(
                dependency
            )
        )

        # Optional registry lookup for the current ecosystem.
        if license_name is None:

            registry_license = _query_registry_license(
                dependency
            )

            if registry_license:
                license_name = registry_license
                classification = _classify_license(
                    license_name
                )
                message = (
                    f"Dependency '{dependency.name}' "
                    f"resolved via registry metadata as "
                    f"'{license_name}'."
                )

        # AI-assisted fallback when package metadata is unavailable and the
        # previous classification is still unknown.
        if (
            license_name is None
            or classification == "UNKNOWN"
        ):

            web_license = _query_web_license(
                dependency.name,
            )

            if web_license:
                license_name = web_license
                classification = _classify_license(
                    license_name
                )
                message = (
                    f"Dependency '{dependency.name}' "
                    f"resolved via web search as "
                    f"'{license_name}'."
                )

            if (
                license_name is None
                or classification == "UNKNOWN"
            ):
                ai_license = _query_ai_license(
                    dependency.name,
                    dependency.ecosystem,
                    dependency.version,
                )

                if ai_license:
                    license_name = ai_license
                    classification = _classify_license(
                        license_name
                    )
                    message = (
                        f"Dependency '{dependency.name}' "
                        f"resolved via AI-assisted enrichment as "
                        f"'{license_name}'."
                    )

        if classification == "UNKNOWN":
            unknown_count += 1
            warnings.append(message)

        elif classification == "COPYLEFT":
            copyleft_count += 1
            warnings.append(message)

        updated = dependency.model_copy(
            update={
                "license": license_name,
            }
        )

        updated_dependencies.append(
            updated
        )

    audit_entry = (
        "LicenseAgent: analyzed "
        f"{len(updated_dependencies)} dependencies; "
        f"{unknown_count} unknown licenses; "
        f"{copyleft_count} copyleft licenses"
    )

    return {
        "dependencies": updated_dependencies,
        "scanner_warnings": warnings,
        "audit_log": [audit_entry],
    }