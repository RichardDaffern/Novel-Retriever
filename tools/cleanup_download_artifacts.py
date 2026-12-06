"""Remove current-run, exact-plan recovery artifacts only after final publication."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


def cleanup_ids(plan, run_id, final_id, artifacts):
    key = plan["key"]
    if not re.fullmatch(r"[0-9a-f]{20}", key) or not run_id.isdigit() or not final_id.isdigit():
        raise ValueError("Invalid run, final artifact or chapter plan identity")
    expected_final = f"novel-{run_id}-{key}"
    final = [a for a in artifacts if a.get("name") == expected_final]
    if (len(final) != 1 or str(final[0].get("id")) != final_id
            or final[0].get("expired") is not False):
        raise ValueError("Final artifact not uniquely verified; keeping recovery files")
    targets = {f"chapter-plan-{run_id}-{key}"}
    for piece in plan["pieces"]:
        first, last = piece["start"], piece["end"]
        if type(first) is not int or type(last) is not int or not 1 <= first <= last:
            raise ValueError("Invalid plan range")
        name = f"chapter-batch-{key}-{first:05d}-{last:05d}"
        if piece["name"] != name:
            raise ValueError("Plan artifact name mismatch")
        targets.add(name)
        targets.add(f"partial-batch-{run_id}-{key}-{first}-{last}")
    chosen = [a for a in artifacts if a.get("name") in targets]
    ids = [a["id"] for a in chosen]
    if (any(type(i) is not int or i < 1 or str(i) == final_id for i in ids)
            or len(ids) != len(set(ids))):
        raise ValueError("Invalid intermediate artifact IDs")
    return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--final-id", required=True)
    parser.add_argument("--expected-key", required=True)
    args = parser.parse_args()
    repo = os.environ["GITHUB_REPOSITORY"]
    run_id = os.environ["GITHUB_RUN_ID"]
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if plan.get("key") != args.expected_key:
        raise ValueError("Plan key does not match trusted prepare output")
    response = subprocess.run(
        ["gh", "api", "--paginate", "--slurp",
         f"repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100"],
        check=True, capture_output=True, text=True, timeout=90,
    )
    artifacts = [item for page in json.loads(response.stdout) for item in page["artifacts"]]
    ids = cleanup_ids(plan, run_id, args.final_id, artifacts)
    for artifact_id in ids:
        subprocess.run(["gh", "api", "--method", "DELETE",
                        f"repos/{repo}/actions/artifacts/{artifact_id}"],
                       check=True, timeout=60)
    print(f"Removed {len(ids)} recovery artifacts; retained final artifact {args.final_id}")


if __name__ == "__main__":
    main()
