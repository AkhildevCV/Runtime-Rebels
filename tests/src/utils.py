# Utility functions for AegisChain integration

def format_pr_title(cve_id: str) -> str:
    """Format standard PR titles for automated security fixes."""
    return f"fix(security): patch vulnerability {cve_id}"

def validate_github_repo_url(url: str) -> bool:
    """Simple check for valid GitHub URLs."""
    return url.startswith("https://github.com/")
