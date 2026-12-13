# Final manuscript review · 13 December 2026

Internal editorial and mathematical review. No independent external peer review took place.

## Submission file

[One compiled paper](../manuscripts/extended/extended-paper.pdf) and [LaTeX source](../manuscripts/extended/extended-paper.tex). The abstract update follows manuscript revision `5026fb7`. Identify the final revision with `git log -1 --format=%H -- manuscripts/extended/extended-paper.pdf`. The introduction revision following `5f028ff` groups the contributions into bounds, feasible policy optimization and inspection depth. Only page 1 changed. The revised abstract identifies the reported 55.1% as a decrease in mean additive lower-bound gap over the 41 feasible instances, verified against results/theory02.jsonl. The rebuilt first page was visually checked and extracted text for pages 2–20 matches the preceding version.

| Component | PDF pages | Count |
|---|---|---:|
| Main text through conclusion | 1–9 | 9 |
| References | 10 | 1 |
| Supplementary Appendices A–J | 11–20 | 10 |
| Complete PDF | 1–20 | 20 |

SHA-256 `40db2c25db39cbf9c73a1fdd5925629ba98698eb29a7682385207cdd6e6e1eee`

The author line matches the prior manuscript and revision records, Boyang Yan, Department of Computer Science, University of Virginia. The PDF metadata matches the title and author. The standard 10-point article class, letter paper and 0.85-inch margins are unchanged. The references and supplement start on separate pages.

## Editorial decisions

The introduction asks how much costly observations can change attainable risk and cost before the orchestrator builds all adaptive policies. The three contributions distinguish the envelope, its use in policy pricing, and the separate depth analysis. The main paper now states the all-budget result as Proposition 3, supported by the prefix argument in Proposition 2 and the full hull construction in Appendix H. The evaluation answers five questions, covering correctness, lower bounds, depth, time and limits. Table 2 brings the strongest post-selection comparator into the main text. The supplementary sections retain the prior proof details, unfavorable results, numerical correction, configurations and replication commands.

The three two-panel vector figures are generated only from archived JSONL by manuscripts/extended/figures/publication.py. Figure 1 pairs the cost gaps with a real solver trace from the synthetic model. Figure 2 pairs depth risk with fee-stratified timing. Figure 3 separates available policies from completed unrestricted decisions. Earlier figures are preserved. No research algorithm, simulator, experimental configuration, raw result or test was modified. No experiment or regression suite was run. The 162 passing tests belong to the frozen review checkpoint `8b075f19e13ef0e3069cc8837c716d4bb40030a2`.

## Adversarial checks

| Question | Disposition |
|---|---|
| Does the certificate require an executable state revelation? | No. The erasure model supplies a lower bound. Only a real tree or lottery enters the upper bound. The order applies to the relaxed model. A binary channel need not attain the bound. |
| Can the price search exclude an unsafe component? | Individual trees may violate the service limit. Supporting prices apply to the shared ex-ante constraint. The allowance is subtracted once at the root. A solver without a witness cannot return a finite cost gap. |
| Does complementarity invalidate screening? | Low standalone value is insufficient. The local threshold covers all remaining probes at one price. Joint block independence is required for the separate block rule. The supplement retains parity and shared-noise counterexamples. |
| Does polynomial complexity carry over? | The candidate count is for an explicit table and the relaxed frontier with binary risk. Schedule construction, rational bit growth and unrestricted pricing remain separate. |
| Is the result original? | Priority remains unresolved. The paper credits the channel comparison, Pandora rule, test ordering and constrained policy pricing. The candidate result is the joint all-budget characterization given the specified summaries. |
| Does a stronger certificate win in practice? | The enhanced root control reverses the registered aggregate advantage. The retrospective fallback ties all outcomes on the sample and has no general certificate. Timing protocols, numerical precision and selection after seeing the cases limit interpretation. |
| Is the cloud model calibrated? | No. Two synthetic sites and four workflow/deadline combinations cannot establish measured operating savings. Public trace, benchmark and price references supply context only. |
| Has the prior scientific verdict changed? | No new evidence was introduced. The prior internal weak-reject assessment still applies to general algorithmic performance and novelty. The manuscript now makes the narrower claim explicit. |

## Evidence and bibliography

Read-only checks included the following archived sources. Aggregates were compared to the manuscript without regenerating observations or resampling the data.

- results/fg01_confirm.jsonl and results/review01_exact.jsonl support the 41 feasible and 23 infeasible outcomes, depth restrictions, case 55, wall times and interim gaps. The original interval and preregistration were checked against the recorded audit in FINAL_ADVERSARIAL_REVIEW.md and the FG-01 lock. The interval pertains to the registered comparator only.
- results/theory01.jsonl and results/theory02.jsonl support the 8 versus 12 stop certificates, conditional risk bounds, inspection spending and mean additive gaps 0.4861 and 0.2181 on the same 41 feasible cases. These are lower-bound gaps in normalized units.
- results/fg01_challenge.jsonl, results/review01_paired.jsonl and results/review02.jsonl support the timing distinctions. Including replay, sums of within-case median wall times were 191.01, 341.18 and 488.40 ms for fallback, enhanced root and overlap pricing. No comparison mixes timers.
- results/fg01_integer.jsonl, results/fg01_conflict.jsonl and results/fg01_stress2.jsonl support the risk-only shortcut, workload scale, perturbations and bounded timeouts. All post-lock controls remain exploratory.

All 24 cited keys have bibliography entries and all entries are cited. Checks used publisher DOI metadata, original articles and author preprints, proceedings and official dataset documentation. Examples include [Weitzman](https://scholar.harvard.edu/files/weitzman/files/optimalsearchbestalternative.pdf), [Blackwell](https://doi.org/10.1214/aoms/1177729032), [Makur and Singh](https://arxiv.org/abs/2309.08475), [Chen et al.](https://jmlr.org/papers/v17/16-185.html), [Walraven and Spaan](https://www.jair.org/index.php/jair/article/view/11216), [RAO*](https://cdn.aaai.org/ojs/10423/10423-13-13951-1-2-20201228.pdf), [CICS](https://arxiv.org/abs/2412.03860) and [LLMSched](https://arxiv.org/abs/2504.03444). The bibliography follows citation order. Publisher metadata supplied missing page ranges for Blau and Kwon et al.

## AI use and author check

The repository handover calls for disclosure. The revision log records the author's later explicit instruction to remove the paper's disclosure paragraph. This revision preserves that choice. [UVA guidance](https://ai.provost.virginia.edu/guidance-for-faculty-and-students) makes instructor permission material. The historical course files name different courses. The [Fall 2026 listing](https://uvacsadvising.org/semester/1268/specialtopics.html) does not specify the applicable report disclosure rule. No assignment-specific instructions or target venue requirements were verified. The author should check the actual assignment and submission form before submission. An accurate summary of assistance is that generative AI contributed to mathematical development, software, experimental analysis, manuscript drafting, figure preparation, literature checks and internal review. This record does not establish course compliance.

## Build and inspection

Compiled with latexmk -pdf -interaction=nonstopmode -halt-on-error extended-paper.tex from manuscripts/extended. The final log contained no warnings, unresolved references or box issues. Checked the extracted page boundaries, citations, seven proposition numbers, three numbered equations, three figures and nine tables. Rendered and visually inspected all 20 final pages, including the small labels and legends. The committed PDF hash matches the compiled output. No remote push was requested.
