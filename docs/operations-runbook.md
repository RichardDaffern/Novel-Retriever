# Operations and recovery runbook

Use [AGENTS.md](../AGENTS.md) for binding engineering instructions and [current status](current-status.md) for a dated checkpoint. This runbook describes operations, not blanket permission to dispatch or publish. Detailed historical campaign evidence remains in [the previous runbook](https://github.com/RichardDaffern/Novel-Retriever/blob/0e469b3426e66c0365895898d598f18a5e63645b/docs/operations-runbook.md).

## Preflight

Inspect current main, open PRs, runs, exclusions, blocked retries, source identity, author/edition and exact expected range. Verify permission to archive and publicly share before GitHub Actions. Prefer authorised local processing when sharing is not allowed. A structural TOC pass, public page or green dispatcher does not establish rights or original-work completeness. Keep force off unless reviewed recovery requires it; operator batch limit ten titles, two active bulk runs. Do not reactivate retired campaigns or retry deterministic TOC failures unchanged.

## Normal acquisition and handoff

Use [download guide](download-guide.md) and [website support](website-support.md). The shared bulk workflow routes exact URLs to five reusable child workflows; dedicated site actions also accept explicit rights confirmation. NovelFull uses 200-chapter batches, FreeWebNovel 50 and ReadNovelFull 100; WuxiaClick is restricted to at most 20 chapters and its source allowance; Scribble Hub is allowlist-only. Verify current parallelism before dispatch.

| Stage | Required evidence |
|---|---|
| Selected | Reviewed source identity, scope, permissions and exclusions |
| Downloaded | Every expected chapter position, distinct readable body, correct source/range |
| Assembled | Valid EPUB/TXT/manifest, SHA-256, cover and metadata provenance |
| Published | Exact current-run final artefact ID and metadata-only registry PR merged |
| Available | GitHub actual artefact existence and expiry |
| Exported | One verified ZIP per novel; inspect manifest/checksums and conflicts |
| Imported | Separate authorised controller confirms private dataset update |
| Visible | Reader independently confirms actual ingestion |

Download jobs use read-only repository permissions. Registry publication runs separately, validates the exact final artefact outside the checkout, checks real expiry and regenerates metadata from latest main before automatic PR merge. If merging is blocked, preserve the artefact and manual PR link. Do not bypass branch rules. ReadNovelFull cleanup requires successful registry publication and an exact current-run plan/final identity; recovery material survives failure. Report failed cleanup separately from a completed novel.

## Recovery and troubleshooting

| Symptom | Response |
|---|---|
| Wrong/missing chapter, mismatched TOC, duplicated prose | Stop; inspect exact source and edition; regression test before retry |
| Transient timeout | Inspect job/step logs and checkpoint; reuse only trusted complete batches |
| Partial bulk failure | Use verified previous-run retry manifest; never redownload successful books merely because overall run failed |
| Expired/missing artefact | Registry is history, not a live inventory; verify local backup/controller before authorised reacquisition |
| Registry PR blocked | Check permissions, branch rules, conflict and exact metadata-only diff; no broad bypass |
| FreeWebNovel suffix | Audit extracted generated outputs with tools.freewebnovel_titles; preserve body/order; no redownload solely for title suffix |
| Cover/synopsis issue | Use provenance-aware cover/metadata tools and [dedupe guide](cover-and-deduplication.md); missing source metadata stays missing |
| Access denied/locked page | Stop; no bypass. Use authorised local files if available |
| Windows ZIP or PDF failure | Inspect local log, preserve original, validate with focused tests; see [PDF guide](pdf-to-novel.md) |

## Collection and housekeeping

Use Download-All-Novels.cmd with GitHub CLI to save verified local ZIPs. Existing valid copies are skipped; invalid/conflicting copies remain for review. Export Completed Novels is a manual aggregate of available complete artefacts, not a private upload; inspect manifest and SHA256SUMS before handing individual ZIPs to the authorised controller. Alternatively the Controller's cloud-import workflow accepts a completed export run ID (not an individual download run), verifies the bundle and defaults to preview; applying requires explicit opt-in on the Controller side. Covers-only workflow does not download chapters.

Retired workflow definitions are absent from main but GitHub may retain historical entries. Inspect every candidate run and artefact, prove backups or expiry and preserve registry evidence before authorised deletion. Do not delete live recovery/download outputs to tidy the sidebar. Do not add a privileged cleanup workflow merely to work around missing administrative access. Shorten future retention and reduce duplicate uploads/CI/cache use only after assessing actual recovery needs; see [standing policy](../AGENTS.md#actions-housekeeping-and-zero-cost).

## Verification and handover

Follow [handover template](agent-handover-template.md) and source-specific tests. Report exact ref, PR, run IDs, relevant job conclusions, artefact IDs/expiry, unresolved risks and owner steps. Distinguish historical records, current CI and live verification; never include credentials, private reading history or private coordination data in public logs or docs.
