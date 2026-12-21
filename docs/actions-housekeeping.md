# Actions housekeeping and zero-cost policy

## Observed baseline

Inventory on 22 December 2026 (IST), main `9447d40f29081acc5d19e50f456adc21b4637083`, paginated GitHub API: 1,422 workflow runs, 3,369 listed artefacts, 5,997,095,318 logical compressed bytes (approximately 6.00 GB; not billed GB-hours). No listed expired artefacts, active or queued runs at inspection. Nine workflow files; 1,214 CI runs including 640 cancelled, 34 former PDF CI runs, 12 retired WebNovel diagnostic runs and six retired one-off campaigns. Dynamic Dependabot is separate. Cache inventory and branch protection API access unavailable. No paid services or quota increase.

| Artefact family | Count | Logical bytes |
|---|---:|---:|
| Chapter batches | 2,384 | 2,825,834,148 |
| Novel-prefixed (includes cover outputs) | 198 | 2,356,431,897 |
| Completed export bundles | 3 | 545,154,048 |
| Bulk recovery bundles | 42 | 155,942,678 |
| Partial batches | 208 | 16,490,158 |
| Synthetic CI | 10 | 42,545 |
| Remaining plans, reports, manifests and other outputs | 524 | 97,199,844 |

Counts/bytes are API observations, not a proof of recoverability or billing; the repository can change while paging. No individual book or private import was inspected. Historical campaign runs still have potentially useful unexpired outputs.

## Implemented policy (prospective)

| Output | Previous | New requested |
|---|---:|---:|
| Routine synthetic CI output | 3 days | No upload; checks and JSON report in log |
| Verified chapter batches/plans | 90 days | 30 days |
| Failed scratch checkpoints | 90 days | 7 days |
| Bulk selection/retry manifest | 90 days | 30 days |
| Bulk performance report | 90 days | 7 days |
| Final books, covers, completed exports, potentially unique partial-success bundle | 90 days | 90 days |

Verified batches are expensive to regenerate, and deferred retries can span multiple weeks; 30 days is a compromise. Preserve final packages and exports because the registry and downstream preview/import depend on actual availability; do not assume import completed. Partial scratch is diagnostic; existing completed-batch recovery is retained. Actual expiry is set by GitHub. Existing artefacts are unchanged.

CI uses PR validation and main pushes; no duplicate feature-branch push run before/on PR. Same-event concurrency still cancels superseded CI. All six checks, including both PDF platforms and offline synthetic assertions, remain. Optional live metadata check runs on main only. CI pip caches removed; operational download jobs retain lock-keyed pip caching to avoid repeated package transfers. No new workflow, elevated privilege, or dispatch.

## Historical cleanup disposition

The GitHub connector has read-only Actions inventory and no direct deletion or cache-list operation. No historical artefacts, runs or caches were deleted; verified reclaimed bytes = 0. Existing workflow definitions for one-off exports and diagnostics are already retired; historical runs may still appear. Do not delete unexpired novel/export/recovery artefacts based solely on age/name or a registry row. For direct owner-authorised cleanup, use the repository's Actions UI or authenticated GitHub CLI; list and verify exact IDs, source run, final archive and registry/consumer references first. Synthetic outputs from superseded CI are regenerable; retain current audit/check evidence. Delete only reviewed IDs, re-list afterwards and record actual logical bytes; avoid deleting whole runs if any referenced evidence or outputs remain. Expired artefacts may already be automatically removed. Do not add a privileged cleanup workflow solely to overcome missing administrative access.

Future agents must check inventory, cache, retention, duplicate triggers and dependencies before material work, preserve required checks and recovery, and report measured before/after results or access blockers. Prefer one-day necessary routine CI artefacts, seven-day failure diagnostics, longer only with documented operational need. Synchronise material changes privately using the existing coordination process.
