# Feasibility-guided CBRIA research session, 2026-12-12

## Executive finding

[The paper](../manuscripts/extended/extended-paper.pdf) separates a minimum service-risk depth problem from an anytime economic optimization problem. The user-specified start was 41f783665cf827f7f1a2544ca4b9c590d8e003e5. The local solver and protocol lock is 88f92b3. Use git log -1 --format=%H -- research/FEASIBILITY_GUIDED_CBRIA_RESEARCH_REPORT.md for the delivery revision. The final checkpoint contains this report, all new observations and the 16-page paper.

A full all-depth audit was too expensive to justify as mandatory preprocessing. The unrestricted solver uses a perfect-state rejection and fixed-order full-answer risk witness only when immediate schedules cannot meet the service budget. It prices new columns at a restricted master's risk price and bounds unfinished subtrees by charging at least the cheapest next reading before granting free clairvoyance. The resulting feasible lottery and lower bound apply to the unrestricted randomized problem. The structural audit developed later is a distinct result. It explains the plateau between one and two readings and permits much faster risk-only calculations on a restricted class.

## What was tested

- Replayed the CERT-03 summary. The historical lock had 31 feasible cases out of 48, two requiring depth three. One gain over a two-probe cap came at zero fee. History-dependent screening removed 520 choices while saving just 18 unique cached histories relative to root-only screening. These observations were used for development.
- FG-01 pilot on those 48 exposed draws used the pre-shortcut solver. That artifact is retained for context only. After the pilot we added free-answer fixed-order pricing and perfect-state rejection. We fixed timeout classification in the initial risk stage. Tests enforce that an interrupted attempt cannot silently report infeasibility. The decimal oracle requires exactly normalized binary columns. The scale generator rounds complementary probabilities to two decimal places so that 0.90 and 0.10 sum exactly. The archival development settings and validation split are distinct.
- Validation used 12 draws from seed 7201. The fresh synthetic split used 64 draws from seed 7202. Source hashes and preregistration appear in TASK_QUEUE.md at 88f92b3. Method order seed 7203. The registered primary comparison includes every draw, including infeasible cases. Wall budget 360 seconds and CPU 300 seconds per locked batch, with cooperative two-second calls for price variants. No confirmatory timeout or subsequent retuning. Earlier archival cases remain development data.
- All experimental inputs, controls, scale tiers and perturbations are specified in the manuscript, especially Appendices D–G. The inherited generator uses configs/joint_resource_voi/opportunity_screen_20261212.json with overrides in run_cert01.inputs. Inputs are synthetic normalized costs with zero probe delay. No GPU, network service deployment, paid resource, proprietary telemetry or imported cloud price was used. Only solver and build measurements are local empirical evidence. All timings use an Intel N100 on Linux with Python 3.14.10. Single-process wall timing excludes common table construction and final policy replay unless explicitly labeled.
- The tracked JSONL field x orders pattern, common deadline, compute probability, compute correlation, network probability, risk cap, common fee and sensor count. The independent risk audit uses fractions for the supplied floating entries. The price solver uses exact decimal rational models and integer score comparisons. The archived frontier uses floating arithmetic. Comparisons use 1e-8 in total cost and 1e-9 replay risk tolerance. The stored progress traces are float exports of exact internal brackets. They record completed checkpoints, not partial recursive values. The first risk witness entry's depth records the maximum number available. The other trace depths record pricing limits and need not equal the maximum execution depth of the retained lottery.
- FG-02 tested up to three two-task chains. The first run stopped at the original four-task guard after 34 rows. Its partial file was preserved. An opt-in max_tasks=6 keeps the original default and enabled the second run. The second file is authoritative. Only two-site, eight-world experiments are included. Setup times on scale cases are exploratory and may include host contention. No control methods were tuned against the new locked outcomes.

## Results and adversarial review

The full locked sample produced 41 feasible optima and 23 proven infeasible cases. The depth cap of three matched feasibility but lost eight costs, exclusively on zero-price draws. Depth four tied all 41 optimum costs and supplied no general unrestricted bound. Among the 40 common cases the mean gain versus optimal single sensing was 0.00254 normalized units. This falls far short of evidence for a large monetary benefit. One case needed depth three and had an optimum of 4.40681 units. Its mean purchase count was 1.73361. The probability limit was 0.15. The all-depth audit gave risks 0.20, 0.1544, 0.1544 and 0.14756 through depth three.

The paired mean saving in wall milliseconds against the registered root-only control was 4.24662, bootstrap interval [1.13939, 7.65820], median 1.36762. Win/tie/loss 37/0/27. Resample 64 pairs with replacement 10,000 times with seed 7204. The aggregate ratio is 747.83/476.05, about 1.57. Including table construction leaves a 4.3% reduction. Free readings explain the aggregate gain. At positive fees the proposed method was slower in total. At 5 ms the price solver had 41 feasible policies versus 26 completed feasible root-only calls. Direct pricing also had 41 and its median first feasible time was marginally shorter. The corresponding frontier code only emits the final result. These observations do not prove universal faster discovery.

FG-03 was a deliberate attempt to disprove the speed narrative after opening the results. Equalizing the free-probe and early risk checks gave the enhanced frontier an aggregate of 339.9 ms against 473.1 ms for FG over sums of five-run medians. FG won 10/64. This is the strongest measured control. The same 64 draws were reused with a different method, so this comparison is exploratory. Removing memoization and using longer panels exposed timeouts. On chain panels with 10 and 12 probes the cooperative one-second FG limit returned [1.4569,1.491964], absolute gap at most 0.035064. These are bounds, not verified equality to a full optimum. Two direct calls and one uncached six-probe call were also bounded. Trace timings can exceed the nominal budget. Memory numbers cover traced Python allocations, not machine RSS.

FG-04 used the exposed failure profiles to derive Proposition 2 and its fee inequality. An exact binary conflict calculation matched all 448 depth entries on 64 cases. A stronger integer Bellman control also matched to 1e-12. One-profile instances are trivial. On the 15 two-profile cases, five-round sums of median times were 20.48 ms versus 129.10 ms for integer Bellman. All 64 took 34.44 versus 136.77 ms. The 20-report result computes risk only with two recurring quality tiers. It cannot be extrapolated to a general 20-probe optimizer. This component was developed after the lock and was not used to produce the locked solver speedup.

The proof relies on conditional independence, joint nuisance irrelevance on conflict sides, and the garbling order of side-symmetric channels. Individual nuisance independence is insufficient, as shown by parity. Risk-only action elimination would be invalid in the economic solver. The fee inequality is conservative and may not be added to an existing dual bound that already accounts for fees. Finite convergence assumes no interruption, finite actions, exact arithmetic, optional one-use measurements and root randomization. The code does not model nonzero measurement delay, evolving states or conditional SLO constraints. No field calibration, general novelty claim, or external peer review was established. Antigravity remained unavailable by user report. This is adversarial self-review with separate implementations, not independent external replication.

## Artifact map and reproduction

All result names below refer to results/fg01_*.jsonl. dev is the pilot and validation the 12 calibration checks for algorithm design. confirm supplies the primary numeric table, runtime and gap curves. stress is the partial prefix and stress2 supplies perturbations, scale, validation memory, symmetry and fixed sets. challenge supplies enhanced controls. conflict and integer supply the structural and integer audit timings. Exact commands from the repository root follow. Temporary output paths avoid overwriting any tracked evidence. The post-hoc scripts read the archived confirmatory designs. The summary command reads archived evidence and rebuilds both figures.

```sh
export PYTHONPATH=src
out=$(mktemp -d)
export MPLCONFIGDIR="$out/mpl"
python -m compileall -q src scripts tests
python -m pytest -q
python scripts/summarize_fg01.py
python scripts/run_fg01.py validation "$out/validation.jsonl"
timeout 360 python scripts/run_fg01.py confirm "$out/confirm.jsonl"
timeout 360 python scripts/stress_fg01.py "$out/stress.jsonl"
timeout 240 python scripts/challenge_fg01.py "$out/control.jsonl"
timeout 120 python scripts/conflict_fg01.py "$out/conflict.jsonl"
timeout 180 python scripts/integer_fg01.py "$out/integer.jsonl"
(cd manuscripts/extended && latexmk -pdf -interaction=nonstopmode -halt-on-error extended-paper.tex)
pdfinfo manuscripts/extended/extended-paper.pdf
sha256sum manuscripts/extended/extended-paper.pdf
git diff --check
```

154 tests passed, including the 100-table random check with seed 7101 over seven pricing variants, exact lottery, parity, certificate interval and interruption cases. All pages were visually inspected. Main pages 1–8, references 9, supplements 10–16. Archived PDF SHA-256 82f2a36abe762a411841788c9fb866fc2e98ba7f23122f96904c6b95a09dadd5. Recompilation may change metadata.
