# Self-hosted inference parameter register

**Status:** Initial source review; no provider/GPU measurement has been run from this repository. These values define interfaces and guardrails, not a calibrated performance model. Source access date: 2026-12-11.

| Parameter | Value / scope | Evidence type | Source and limits |
|---|---|---|---|
| Reference model | Meta Llama 3.1 8B Instruct | Model identity | NVIDIA's self-hosting system card lists the model; use identical model revision, tokenizer, prompt, decoding settings, and quantization for local endpoint comparisons. |
| Exact model revision | Not pinned in current reference configuration | Missing measurement prerequisite | `configs/inference/reference.json` deliberately says `not_pinned`; no local inference run has been made. The code's `quality_comparable()` returns false without an identical pinned revision. |
| GPU memory, FP8 | 8 GB minimum; 16 GB recommended | Vendor deployment requirement | [NVIDIA model system card](https://build.nvidia.com/meta/llama-3_1-8b-instruct/systemcard). This is an NIM deployment requirement, not a universal lower bound for every serving stack. |
| GPU memory, BF16 | 16 GB minimum; 33 GB recommended | Vendor deployment requirement | Same system card. L4 24 GB meets the stated minimum but not the recommended BF16 capacity; the initial cross-device controlled profile therefore uses FP8 consistently where compatible. No FP8/BF16 quality equivalence is assumed. |
| GCP `g2-standard-4` | One NVIDIA L4, 4 vCPU, 16 GiB host memory; listed base price $0.706832276/hour | Current public list-price/specification snapshot | [Google Cloud accelerator-optimized VM pricing](https://cloud.google.com/products/compute/pricing/accelerator-optimized) lists the machine, accelerator, components and prices; region and consumption mode affect price. Use the page snapshot only as a dated public anchor, not a universal market price. The separately billed disk, network and tax are excluded. |
| L4 capacity | Up to 24 GB GPU memory per L4 (AWS documentation reports 24 GB; instance table expresses 22 GiB) | Vendor hardware specification | [AWS G6 description](https://aws.amazon.com/ec2/instance-types/g6/) and [EC2 accelerated instance table](https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html). Do not mix decimal GB and binary GiB without conversion. |
| Serving latency metrics | Queue delay, TTFT, TPOT/ITL, end-to-end latency, output throughput | Benchmark definitions | [vLLM serving benchmark documentation](https://docs.vllm.ai/en/stable/benchmarking/cli/) documents server queue time and TTFT separately; [MLPerf Client benchmark](https://mlcommons.org/benchmarks/client/) distinguishes time-to-first-token from subsequent output-token rate. Aggregate tokens/s is not per-request decode speed. |
| Example public L4 performance envelope | L4 batch output throughput rises with batch size; published system results span about 92–513 output tokens/s across serving engines for batch sizes 16–128; single-stream TPOT is reported around 0.09 s/token for one engine | External benchmark report; not adopted as calibration | [Public benchmark paper](https://openreview.net/pdf?id=ubZyjXJKhm) is marked under review and pools three model families for some L4 summary figures. Different engine, batch, model, context, and concurrency change the metric. These figures only motivate recording configuration and measuring TTFT/TPOT/queue separately; they are not assigned to the FinAgentOps Llama profile. |
| OAT API costs and tokens | Per-node model label, input/output tokens, service duration and observed API charge | Measured trace fields from supplied artifact | `results/open_agent_traces/workflows.jsonl`. The traces include GPT-4o and Claude 3.5 Sonnet; model versions are recorded inconsistently and do not establish equivalence to Llama 3.1 8B. Keep these as the API reference, never add their API charge to successful self-hosted inference for the same request. |
| Decode/prefill throughput, endpoint queue, availability, cold start, private GPU rate, spot interruptions | Not yet calibrated | Pending measurement or explicitly synthetic scenarios only | No numerical values are included in the validated model until a hardware/serving benchmark manifest records model hash, precision, GPU SKU/memory, software versions, context, arrival trace, concurrency, TTFT/TPOT percentiles, queue, GPU utilization and failures. |
| Context cap | 8,192 tokens in the exploratory config | Synthetic workload bound | A computational scenario cap, not the model's claimed maximum context or proof of KV-cache feasibility. GPU compatibility still needs concurrency- and cache-aware measurement. |

## Cost and latency contract

For request `j`, the token-billed API cost is

\[
C_j^{API} = (n_j^{in} p_{in} + n_j^{out} p_{out})/10^6,
\]

or the observed trace charge when reconstructing the existing API reference. An API request accrues no GPU instance charge. For a reserved self-hosted endpoint used over `T` hours, infrastructure cost is `r_GPU T` once per provisioned endpoint; it is not also charged per token or per active second. Under usage-based GPU-second billing, the alternative is `r_GPU t_j/3600` for that request and no reserved-hour charge. A hybrid workflow routes each request to exactly one selected endpoint, so API and GPU charges coexist only for distinct requests or an explicitly modeled fallback event.

For an eligible self-hosted endpoint, the first-order single-request latency decomposition is

\[
L_j = Q_j + I_j + T_{TTFT} + n_j^{in}/R_{pre} + (n_j^{out}-1)/R_{dec},
\]

where `Q` is queue delay, `I` is cold-start plus model-load overhead when the endpoint is cold, and `R_pre`,`R_dec` are separately measured prefill/decode rates. For the initial queue baseline only, Poisson arrivals with deterministic service can use M/D/1 mean wait `Wq = lambda s^2/[2(1-lambda s)]` when `lambda s < 1`; this does not model continuous batching and cannot substitute for a serving benchmark.

## Information-value benchmark

For finite infrastructure states `theta`, prior `p(theta)`, actions `a`, and total operating cost `C(a,theta)`, the expected-cost benchmarks are

\[
EVPI = \min_a E[C(a,\theta)] - E[\min_a C(a,\theta)],
\]

\[
VOI(Y) = \min_a E[C(a,\theta)] - E_Y[\min_a E[C(a,\theta)\mid Y]].
\]

Exact Bayesian likelihood updates are used for noisy observation `P(Y|theta)`. Inspection cost is excluded from gross VOI and subtracted once for net VOI. Thus `0 <= VOI(Y) <= EVPI`; inspect only if net value is positive. Under a persistent state valid for `V` executions and independent blocks, a simple exact benchmark charges one inspection per `ceil(N/V)` blocks. This scaling is not an optimal policy if states drift within a validity block; temporal transition models are separate work.

**Proposition (irrelevant-state information has zero value).** If every action's total cost is state-independent, `C(a,theta)=c(a)` for all `theta`, then EVPI and the gross VOI of every signal are zero. Indeed, the ex-ante minimum, the state-wise minimum, and each posterior minimum are all `min_a c(a)`. Thus an inference simulator that varies throughput but omits any link from throughput to queueing cost, SLA feasibility, availability, or action eligibility cannot produce meaningful economic compute EVPI. This is an exact structural observation, not an empirical FinAgentOps result.

## Evidence gate

Before claiming positive compute-side EVPI or calibrating a deployment decision, capture comparable inference benchmarks for the same model/revision/precision across eligible GPUs, alongside real API billing for a model with an explicitly matched capability. Otherwise the API-vs-local comparison is cost-only exploratory evidence, not an equivalent-quality treatment comparison. Current external API traces remain a preserved reference.
