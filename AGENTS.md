# Novel Retriever: agent operating instructions

## Mission and boundaries

Maintain an independent, local-first Python acquisition, verification and packaging toolkit for works the operator is authorised to archive. The public repository contains code and a metadata-only download registry, not a private media store or reader. GitHub Actions outputs are public publication surfaces. The downstream storage/import controller owns private dataset writes; the reader owns presentation and reading state. No deployment service is operated by this repository.

Read [README](README.md), [current checkpoint](docs/current-status.md), [operations runbook](docs/operations-runbook.md), [source support](docs/website-support.md), [history and decisions](docs/project-history-and-decisions.md) and the relevant implementation/tests. Historical research is preserved in [the previous handbook](https://github.com/RichardDaffern/Novel-Retriever/blob/0e469b3426e66c0365895898d598f18a5e63645b/AGENTS.md) and [retired campaign tree](https://github.com/RichardDaffern/Novel-Retriever/tree/6674b26c9959d7b2f506cc32dc115975ab30c275/campaigns); these are evidence, not executable instructions.

## Mandatory dynamic project-state inspection

Before substantial work:
- With a local clone inspect `git status --short --branch`, `git remote -v`, `git rev-parse HEAD`, `git fetch origin`, `git log -15 --oneline`, working/staged diffs and divergence from origin/main. Never reset, clean, stash or overwrite another agent's changes. Without a clone explicitly record local state as unavailable.
- Verify repository identity/visibility, exact default-branch SHA, recursive tree, relevant entry points, code, tests, locks, recent commits and PR diffs. Inspect open issues/PRs, reviews and overlap before allocating a scoped branch.
- Inspect current Actions definitions, triggers, permissions, queued/running and relevant completed runs, job results, artefacts and actual expiry. This repo has no app deployment; distinguish source merge, CI, actual download, export and downstream import. Recheck consumer contracts where changed.
- Reconcile the actual registry and config exclusions against the requested identity/range; do not infer gaps in the private library from public registry counts.
- Use current source/tests and actual API evidence first, then canonical technical docs, then historical reports and conversation summaries. Label state as implemented/CI-verified, live-verified (exact scope/date), partial/restricted, planned, retired or unknown. Record discrepancies and correct documentation in the same PR.

## Architecture and entry points

| Area | Source of truth |
|---|---|
| NovelFull | `novel_downloader.py`, `tools/chunked_download.py`, FanFicFare runner and HTTP adapter |
| FreeWebNovel | `tools/freewebnovel_source.py`, downloader, chunks, metadata and title normalisation |
| ReadNovelFull | `tools/readnovelfull_source.py`, downloader and chunks |
| Restricted sources | WuxiaClick (20-chapter maximum); Scribble Hub verified same-author cross-post only |
| Mixed bulk | `tools/mixed_source_bulk.py`, recovery and performance tools, reusable child workflows |
| Registry | `tools/download_registry.py`, `tools/publish_registry.py`, `downloaded_novels.json`, generated Markdown |
| Security | `tools/archive_safety.py`, `tools/trusted_artifacts.py`, cover network restrictions and security tests |
| Local handoff | `Download-All-Novels.cmd`, PowerShell retrieval/ZIP scripts; export and dedupe tools |
| Offline import | `tools/import_local_epub.py`, WebNovel saved-page import; `PDF-to-Novel/Convert-PDFs.cmd`, PDF tools |

Use Python 3.12, hash-pinned `requirements.lock` and `requirements-pdf.lock`; regenerate and test locks deliberately, never merge range-only dependency changes that conflict with the lock. Keep original content, exact source identity, ordered chapter positions, SHA-256 checksums, EPUB/TXT agreement, metadata fidelity and cover provenance. Output is one book folder with source.epub, metadata.json, chapters.json, chapter TXT files and optional cover; the local handoff ZIP contains one validated book, not nested unrelated outputs. The downstream Controller also supports preview-first cloud import of a completed Retriever export bundle; it owns opt-in apply and private storage. See the focused [download](docs/download-guide.md), [metadata](docs/metadata-guide.md), [cover/dedupe](docs/cover-and-deduplication.md) and [PDF](docs/pdf-to-novel.md) guides.

## Authorisation and security

- Require documented permission to archive **and publicly share** any hosted output. A public page, matching title, green test, user backlog or checked rights flag alone is not evidence of rights. Use authorised local/private processing otherwise; never bypass access restrictions, quotas, CAPTCHA, paywalls or provider denial. Never publish novel text, archives, credentials or restricted personal information in Git. Do not expose private coordination records or sensitive links in public branches/PRs/logs.
- Use exact verified book URLs, preserve author/edition identity and completeness, honour `config/excluded-novels.json` (90 exclusions at checkpoint) and `config/known-blocked-retries.json`. Default force=false, maximum ten titles per operator batch and two active bulk runs; do not revive consumed campaign markers. Do not retry deterministic failures unchanged.
- Keep download/assembly read-only; isolate repository-write credentials to metadata-only registry publication, with standard-library validation and artefacts outside the checkout. Pin actions; require trusted main-branch dispatch provenance for prior-run reuse, enforce archive and network boundaries and chapter hashes. Do not install arbitrary packages in privileged jobs.
- ReadNovelFull cleanup must run only after successful registry publication, with final artefact identity, exact current-run plan and separate actions-write scope. Failed work retains recovery material. Never broaden the deletion scope or grant blanket bypass.
- Review exact outgoing diff/history, destination, CI exposure, secrets and rights before publication. Routine non-sensitive changes within assigned scope may use reviewed PRs; escalate new material security, confidentiality, destructive, cost or cross-repo risks. Branch protection settings require authorised administration; do not bypass checks.

## Development and CI

```bash
python -m pip install -r requirements.lock
python -m pip check
python -m unittest discover -s tests -v
python novel_downloader.py --self-test --chapter-range 1-2
python -m pip install -r requirements-pdf.lock
python -m unittest discover -s tests_pdf -p 'test_pdf_*.py' -v
```

Run targeted tests while developing and full applicable CI before merge. CI covers Linux, Windows/PowerShell, ZIP packaging, synthetic chapter assembly, dependency/security audit and offline PDF on both platforms. Inspect exact head runs and post-merge main evidence; do not claim live-site or downstream acceptance from synthetic tests. Preserve core entry points, safety assertions and Windows compatibility. Use a separate PR with clear scope, evidence, risk and rollback; do not merge failing or unknown required checks.

## Actions housekeeping and zero cost

Keep the nine current workflow definitions listed in [current status](docs/current-status.md); avoid one-off workflow proliferation. Inspect actual runs, artefacts, cache and retention before material changes; prune only proven obsolete items after verifying recoverability, dependencies, remaining exports and authority. Deleted YAML can leave historical sidebar entries. Deleting runs removes artefacts too. Follow the [Actions housekeeping policy and inventory](docs/actions-housekeeping.md): no routine synthetic uploads; if genuinely necessary, retain routine CI output one day and failure diagnostics seven days. Retain recoverable verified batches/plans and bulk retry manifests 30 days, failed scratch and timing reports seven days, final packages/exports/covers and potentially unique recovery bundles 90 days until the handoff contract and safe replacement are proven. Retention changes are prospective. Inspect and record inventory, deletion candidates, protected references, verified before/after byte counts, CI and unresolved access blockers. Never claim quota savings from logical byte totals alone. Preserve useful novel outputs, recovery and audit evidence. Eliminate duplicate triggers/uploads and unnecessary caches where safe; no paid storage or compute.

## Closure and standing coordination responsibility

Update focused technical docs, dated status and history only where facts changed; use [handover template](docs/agent-handover-template.md). Record exact PR/commit, checks, operational evidence, unverified items, consumer compatibility and next action. After material changes, reconcile this project's passport and affected contracts/registry in the owner's authorised private engineering coordination repository using its own PR/CI rules. Keep private metadata out of public source; record coordination PR/commit or access blocker privately. No new credentials, background monitoring or cross-repo privileges are implied. Never claim synchronisation, merge, download, deployment or import without evidence.
