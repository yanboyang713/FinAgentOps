# Source manuscript TODO register

The source draft `final-paper-revised.tex` is preserved as received. This register accounts for every `% TODO(CODEX)` and `% TODO(CODEX/AUTHOR)` comment in that file as of 2026-12-10. Resolved draft edits are in `manuscripts/course/course-paper.tex` and `manuscripts/extended/extended-paper.tex`; remaining research work is not represented as a resolved claim.

| Source line | Topic in source TODO | Status and disposition |
|---:|---|---|
| 59 | Related work and novelty | Partially resolved in working drafts and `LITERATURE_MATRIX.md`; systematic 30–50 source review and priority/novelty determination remain open. |
| 108 | Simulator assumptions | Resolved in working drafts: independent categorical links, routing, DAG timing, compute, egress, availability and failure penalty are described; assumptions remain synthetic. |
| 139 | Risk parameters and fallback | Resolved: lambda=.5, alpha=.90, epsilon=.10, deadline factor 1.15; empty feasible set invokes minimum-violation fallback, so no unconditional chance guarantee. |
| 185 | Solver, caching, cardinality and runtime | Solver and finite enumeration are described. The full-run runtime was not captured; exact historical caching behavior/provenance needs source-level verification before any performance claim. |
| 199 | Exact DP objective | Resolved: Bellman optimum for expected inspection charges plus terminal posterior score under the finite model; not ex-ante CVaR of realized total cost. |
| 280 | Dataset/version, reconstruction and run counts | Resolved in working draft and metadata: pinned OAT revision; 500 generated traces, 97 excluded, 403 retained; paired two-seed comparison is 806 draws per workflow-policy-topology grouping. |
| 297 | Inspection amortization and SLO metric | Resolved: charges accrue per inspection in a single episode; no amortization or inspection duration. Failure probability includes deadline and sampled availability failure; separately reported miss rate is deadline-only. |
| 310 | Exact result tables | Resolved from saved paired comparison output in course draft; intervals include zero and are stated as inconclusive. Fresh seed-6111 rerun matches all policies except the taskwise greedy baseline; a deterministic edge-order fix reduced its mismatch from 115 to 82 rows, but the historical source revision is unavailable. |
| 333 | Example provenance | Resolved by removing the unsupported illustrative example from the course draft; extended draft retains only a synthetic, explicitly labeled mathematical example. |
| 354 | Future experiments | Resolved as proposed (not completed) work in the working drafts and research plan. |
| 376 | Beyhaghi bibliography metadata | Verified against the SIGecom Exchanges issue; metadata recorded in the bibliography and literature matrix. |
| 379 | Duplyakin bibliography metadata | Verified against the institutional publication record; DOI/year/pages recorded. |
| 394 | Dataset revision and filters | Resolved with the pinned commit and reconstruction counts in the manifest and paper; reproducible dataset artifacts are retained in the repository. |
| 396 | Full bibliography and comparisons | Partially resolved; entries used in the current draft were checked, but full 30–50 source review and nearest competitor analysis remain open. |

The source file also has a non-TODO closing comment at lines 398–399 asserting that significance, bibliography, page count, AI disclosure, and author TODOs are fully resolved. That assertion is stale and is not adopted: novelty review, taskwise baseline provenance, complete visual PDF review, runtime capture, and author verification remain outstanding. The 10-page limit applies to the course draft, not the extended research draft.
