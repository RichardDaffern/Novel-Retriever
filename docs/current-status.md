# Novel Retriever: current checkpoint

**Observed 21 December 2026 (IST).** Source baseline [0e469b34](https://github.com/RichardDaffern/Novel-Retriever/commit/0e469b3426e66c0365895898d598f18a5e63645b), public repository, default branch main. Remote/API review; local working-tree status unavailable. Refresh using [AGENTS.md](../AGENTS.md#mandatory-dynamic-project-state-inspection) before acting.

| Evidence | Observed state |
|---|---|
| Source baseline | PR [#530](https://github.com/RichardDaffern/Novel-Retriever/pull/530) merged; [post-merge CI #47686514931](https://github.com/RichardDaffern/Novel-Retriever/actions/runs/47686514931) six jobs successful |
| Repository activity | No open PRs/issues or queued/in-progress Actions at inspection; subsequent changes may differ |
| Registry | 361 novel identities, 363 complete download entries in downloaded_novels.json; not a count of available artefacts, whole works or private imports |
| Exclusions | 90 global exclusions, 14 known blocked titles and 12 source-specific holds in config |
| Dependencies | Python 3.12, FanFicFare 4.63.0, BeautifulSoup 4.15.0, Pillow 13.0.0; offline PyMuPDF 1.28.2; distribution hashes enforced |
| Deployment | None; hosted Actions and local tools, downstream private ingestion separate |

## Capability state

| Capability | State and evidence |
|---|---|
| NovelFull / FreeWebNovel / ReadNovelFull | Implemented, CI-verified; title-specific live evidence is historical, access/rights/completeness must be rechecked |
| Mixed-source bulk and recovery | Implemented, fixture/CI verified; exact live runs must be checked independently |
| ReadNovelFull lifecycle | [#530](https://github.com/RichardDaffern/Novel-Retriever/pull/530) separates post-publication cleanup and verifies actual final expiry for registry publisher; live cleanup not independently verified |
| FreeWebNovel title fix | [#528](https://github.com/RichardDaffern/Novel-Retriever/pull/528) exact trailing suffix removal, including generated EPUB/TXT/manifest and verified batch repair; existing private copies not audited here |
| Security | [#529](https://github.com/RichardDaffern/Novel-Retriever/pull/529) isolated write jobs, trusted reuse, archive limits, cover network safeguards, required chapter hashes and hashed dependency locks; passing audit is not assurance against all threats |
| WuxiaClick / Scribble Hub | Restricted: max 20 chapters per WuxiaClick run, respect daily allowance; Scribble Hub allowlisted verified same-author cross-post only |
| WebNovel / other unsupported sources | Saved-page/local import or read-only research only; no general hosted downloader or access circumvention |
| Windows collection, offline PDF/EPUB, export/cover/dedupe | Implemented; CI/fixtures verified, Controller offers local ZIP or preview-first cloud export import; actual private import and current export availability not verified |
| Historical campaigns | Retired 26 November; old Actions entries may remain due to run history; never reactivate |

## Current workflow catalogue

- Six download entry points: Library - Bulk Download, NovelFull, FreeWebNovel, ReadNovelFull, WuxiaClick, Scribble Hub.
- Covers - Download and Export Completed Novels - Hugging Face Upload Bundle (reusable operator tools).
- CI (single workflow, six jobs including PDF on both OSes); former standalone PDF CI and WebNovel diagnostic deleted.
- The 21 December baseline requested 90-day operational and three-day synthetic CI artefacts. The subsequent [housekeeping changes](actions-housekeeping.md) eliminate routine CI uploads, use main pushes and PRs (not duplicate branch pushes), request 30-day verified batches/plans and retry manifests, seven-day failed scratch/timing reports, and preserve 90-day final packages, covers and exports. Existing expiry is unchanged. ReadNovelFull still attempts early deletion only after successful publication.

## Historical evidence and unresolved work

Run [46963086168](https://github.com/RichardDaffern/Novel-Retriever/actions/runs/46963086168) registered 1,004 entries and left 12 intermediate artefacts; final expiry was corrected by #530. Older research, source audit, restrictions and campaign results are preserved in [the previous dated status](https://github.com/RichardDaffern/Novel-Retriever/blob/0e469b3426e66c0365895898d598f18a5e63645b/docs/current-status.md) and [history](project-history-and-decisions.md). Historical completion is not live availability, rights clearance or downstream import. No new downloads or artefact deletions authorised by this checkpoint.

Priorities: verify owner-side branch protection (API returned 403, current configuration unknown); review any historical public exposure privately; verify live lifecycle using only an explicitly authorised work; reconcile private imports with the authorised controller; review retention, duplicate CI events and artefact/cache housekeeping without losing recovery data. Historical run deletion requires appropriate access and proof of preserved outputs. No paid services, no source expansion without authorisation. PyMuPDF range-only major upgrade #523 closed; revisit only with regenerated hashed lock and PDF compatibility tests. No confirmed private import, live source recheck or local execution in this documentation review.
