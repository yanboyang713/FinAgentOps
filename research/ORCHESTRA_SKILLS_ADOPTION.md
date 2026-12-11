# Orchestra Research Skills adoption

**Date:** 2026-12-11  
**Install source:** Orchestra Research's official welcome page and the `@orchestra-research/ai-research-skills` package, installed with `install --all` after inspecting the installer.  
**Installed bundle:** installer reported 95 skills; this differs from counts advertised by the welcome page/package metadata and is not treated as a verified canonical skill count.  
**Location:** `/home/yanboyang713/.orchestra/skills`, exposed to Codex through user-level symlinks. The skill bundle is not vendored into this repository.

## Skills read and applied

- `0-autoresearch-skill`: applied its inner experiment / outer synthesis cycle, preregistered hypothesis, explicit budget, negative-result preservation, and continuation-state principles. Its mandatory persistent `/loop` or cron instruction was not activated: FinAgentOps `AGENTS.md` requires bounded iterations and forbids conflicting persistent research loops. Existing `RESEARCH_LOG.md`, `TASK_QUEUE.md`, `DECISIONS.md`, evidence matrix, and handoffs are the source of truth; creating parallel generic `research-state.yaml` / `findings.md` files would duplicate maintained project records.
- `21-research-ideation/brainstorming-research-ideas`: used the problem-first, failure-analysis, and simplicity lenses. This task already has a precise question, so the skill's own guidance against restarting ideation was followed. The falsifiable hypothesis and no-go criterion are recorded in `collaboration/handoffs/INTEG-01_workload_economics_integration.md`.
- `20-ml-paper-writing/ml-paper-writing` and `systems-paper-writing`: read for evidence-to-claim alignment and citation/venue integrity. No manuscript claims or references were changed as part of skill installation.
- `20-ml-paper-writing/academic-plotting`: read in preparation for the post-cutoff manuscript phase. Existing numerical figures will be generated with reproducible Python/vector plotting and traced source data. The optional Gemini architecture-art workflow is not used: it requires a separately authenticated API and does not add value for exact mathematical diagrams that can be drawn directly. No Gemini credential was requested or installed.

## Availability and limits

The installed bundle included the autoresearch, ideation, ML paper-writing, and systems paper-writing skills. A dedicated research-manager and rigor-reviewer skill was not present in the installed skill paths discovered in this environment; the repository's existing task queue, review protocol, tests, and verification report remain in use. The bundle's package count was inconsistent across its public descriptions and install output; retain the install output as the observed count and do not infer missing or extra skills.

Installation changes user-level skill files only. It does not install serving frameworks, Python dependencies, model weights, or GPU software, and it does not grant persistent execution, external-service authentication, or write permissions to another agent.

## Iteration integration

The current `INTEG-01` iteration follows the bounded autoresearch cycle:

1. Hypothesis: trace-derived DAG/token ledgers plus declared endpoint and infrastructure rules can generate valid finite state/action cost and violation matrices for existing exact information solvers.
2. Protocol: development workflows only; holdouts excluded; small exhaustive action/state limits; explicit empirical-versus-synthetic parameter provenance; one capped read-only independent review.
3. Falsification: if infrastructure states do not change an optimal action or feasibility, EVPI is zero for that generated instance and no favorable tuning is permitted.
4. Synthesis: record matrix-generation checks, exact VOI results, failed assumptions, limitations, and next-step decision in the existing research records.

This documents workflow adoption, not a scientific result or independent validation.
