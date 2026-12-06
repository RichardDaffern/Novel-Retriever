"""Only accept prior artefacts from trusted main-branch download workflows."""
from __future__ import annotations
import json
import os
import re
import subprocess
import sys

REPOSITORY = "RichardDaffern/Novel-Retriever"
WORKFLOWS = frozenset({"library-bulk-download.yml", "download-novel.yml",
                       "freewebnovel-download.yml", "readnovelfull-download.yml",
                       "wuxiaclick-download.yml", "scribblehub-download.yml"})


def trusted_run(run: dict, allowed=WORKFLOWS) -> bool:
    path = str(run.get("path", "")).split("@", 1)[0]
    return (run.get("event") == "workflow_dispatch"
            and run.get("head_branch") == "main"
            and run.get("status") == "completed"
            and (run.get("head_repository") or {}).get("full_name") == REPOSITORY
            and (run.get("repository") or {}).get("full_name") == REPOSITORY
            and path in {".github/workflows/" + name for name in allowed})


def verify_run(run_id, allowed=WORKFLOWS) -> bool:
    if not re.fullmatch(r"[1-9][0-9]{0,19}", str(run_id)):
        return False
    if os.environ.get("GITHUB_REPOSITORY") != REPOSITORY:
        return False
    try:
        result = subprocess.run(
            ["gh", "api", f"repos/{REPOSITORY}/actions/runs/{run_id}"],
            capture_output=True, text=True, check=True, timeout=30,
        )
        return trusted_run(json.loads(result.stdout), allowed)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in WORKFLOWS or not verify_run(sys.argv[1], {sys.argv[2]}):
        raise SystemExit("Untrusted previous workflow run; refusing artefact reuse")
