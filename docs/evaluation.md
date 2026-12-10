# Fabryka Eval Standard (draft)

Dec 10, 2026 · Walery Kusznirski ([@relaw](https://github.com/relaw))

Companion to *Fabryka Commons — Enforcing Research Standards*. Commons decides which research results count. This standard decides which benchmark numbers count, and it covers evaluation work only; training work follows Commons. The principle is the same: a number exists only if the pipeline produced it, and the pipeline refuses everything else.

Each rule ends with the gate that enforces it. The gates protect against honest mistakes and convenient shortcuts, not against deliberate fraud. Schemas, thresholds and procedures live in the *Eval Pipeline Specification*. Benchmark cards live in the card directory.

## What a contributor does

A contributor picks a model, a benchmark and a run type. The runner, the harness and CI do the rest.

- **Benchmark cards** are written by maintainers, once per benchmark.
- **Model specifications** for a checkpoint trained in Commons are derived by the runner from the parent's specification and the weights revision in the training record. Maintainers write specifications only for new architectures and for external models. A contributor never fills one in.
- **Evaluation jobs launched from a Commons claim** carry that claim card. Report runs of reference and external models for the public tables are a maintainers' job with its own budget line. They need no claim card and never produce a decision record.
- **The queue pays** for GPU time and for judge, simulator and search calls, within the budget in the admission record. A contributor never needs a paid key.
- **The runner also runs locally.** Anyone can run it on their own GPU. Local records count as trial or fast-proxy runs until the run is replayed through the queue.

## Terms

- **Benchmark card:** the configuration file a harness reads. It is not the Commons claim card.
- **Evaluation record:** the Commons run record of an evaluation job, linked to training by the weights revision. Written by the runner, never by hand, and immutable.
- **Pipeline:** the runner, the counting proxy, CI and the table generator together.
- **Harness:** the authors' evaluation code at a pinned commit, plus the patches listed in the card.
- **Cell:** one model's score on one benchmark in a generated table.
- **Lineage:** the chain of checkpoints a model descends from.

## Run types

- **Report:** the full set as the card defines it. Only these numbers go into comparison tables and reports.
- **Fast proxy:** a benchmark of its own, derived from a full one. It has a frozen item list, its selection method in its own card, its own hash and its own column. It enters use only after its agreement with the full benchmark, in score and in ranking, is measured on reference models. That agreement is shown next to every proxy score. Fast proxies answer internal questions, such as whether a full run is worth its cost, and track checkpoints. They never appear in external reports.
- **Trial:** a smoke test of a harness, a server or a checkpoint on a handful of items. It has a record, is marked as a trial and is shown with diagnostics. It makes no claim about the score.
- **Calibration:** a run under a publisher's settings, kept in the card as a named variant. It checks the harness and never enters a comparison.

The record states how many fast-proxy and trial evaluations of a benchmark the model's lineage went through, and which items they touched, so that tuning on a subset is visible. When enough items remain untouched, the cell also shows the score on those items.

## 1. No record, no number

The runner writes the evaluation record, so a report without it cannot exist. The runner starts the model server itself from the model specification and records its fingerprint. A model reachable only through someone else's API is the one exception: fields that cannot be verified are recorded as declared, the fingerprint is taken at the start and at the end, and a change between them makes the run incomplete. The runner runs harnesses only from the main branch at a pinned commit. Trial and calibration runs may also run a harness from an open pull request. Their records carry that commit and never feed a table.

**Gate.** CI rejects any score table the generator did not produce. A report takes its benchmark numbers from the generator's output, and the report build fails on a number that is not in it.

## 2. The card is the protocol

A card is built from the authors' code at a pinned commit and from their paper. Every field points to its source, or to the rule or deviation entry that sets it when the authors set nothing. A card fixes one configuration for comparisons, so every model in a column runs under the same settings. A publisher's own settings are kept as a named calibration variant. Every difference from the authors is listed as a deviation, including every patch to their code. The card hash covers only the fields that change what is sent or how it is scored.

**Gate.** The runner compares the requests it actually sent (sampling, output limit, message hash, judge) and the items it actually scored with the card. A patch that is not listed fails the run. A changed hash marks earlier results as stale until they are re-scored or re-run.

## 3. The model is pinned

One name means one model specification. A different version, precision or quantization is a different model under a name that says so. A "best of several versions" figure is allowed only as a separate, labelled row outside the ranking. When the benchmark has its own system prompt, that prompt wins; the model's default prompt is used only when the benchmark has none. Reasoning never reaches the scorer, the judge or the user simulator. Whether reasoning stays in the model's own conversation history follows the model specification, which cites the model card.

**Gate.** Before the first item, the server gate checks:

- the model and its context: the longest prompt plus the output limit;
- that reasoning arrives in its own field;
- that every sampling field is sent explicitly, or recorded as not settable;
- one call through each judge, simulator and search path in the card.

## 4. Judges and simulators are pinned

A judge or simulator is named by a dated snapshot, never by an alias, and the provider behind a router is pinned. A new judge or simulator means a new card version. Stored responses are judged again with a successor judge before the old one is retired. A new simulator changes the conversations themselves, so the column is re-run, and cells that are not re-run leave the table. A cheaper judge is allowed in fast-proxy and trial runs only, after its agreement with the card's judge has been measured for each model.

**Gate.** Each reply's judge identity and prompt hash are checked against the card. CI fails when a judge or simulator in an active card nears its announced retirement date.

## 5. Failures are classified, never dropped

Each item ends in one of three states: scored, a model failure from the card's closed list, or an infrastructure error. The state is decided from the error type, the finish reason and the response body, never from the HTTP status alone.

- **Limits.** Token and turn limits charge the model. Wall-clock limits are infrastructure safeguards, unless the benchmark's own protocol scores timeouts as failures.
- **Retries.** A retry repeats a request that got no response. It never replaces a response the model already gave.
- **Incomplete runs.** A run with infrastructure errors is incomplete and stays out of tables until the failed item IDs are re-run.
- **Unscorable items.** An item that still fails after the card's retries is listed by ID as unscorable, next to the score.

**Gate.** Every model, judge, simulator and search call goes through a counting proxy, which also probes live dependencies during the run. Completeness compares the requested item IDs with the scored ones and with the proxy log, never with a flag set by the authors' harness. A harness enters only after a fault-injection test: a killed sandbox, a scorer exception and a failed judge call must each produce an infrastructure error, not a zero.

## 6. Every harness proves itself

A harness enters after a differential test. On the same stored responses, the authors' unmodified scorer and ours agree on every item that no listed deviation covers, and both build identical requests apart from the model name. Where the authors publish a score for an open-weights model with a complete protocol, maintainers also reproduce it once. Card settings are never changed to close a gap that the authors' code or paper does not explain.

Every report and fast-proxy run starts with a known-success run and a known-fail run on a small smoke subset, on the machine that scores.

Some results block a cell until a maintainer who is not the run's author records the cause in a waiver record:

- a score at either end of the metric's range;
- a smoke result outside its band;
- a score equal to the same model's score on another benchmark.

Other results are only annotated in the cell: a score at or below chance level, or a high share of empty or truncated answers.

**Gate.** The runner refuses to score when the smoke run fails. The generator refuses a blocked cell without a waiver record.

## 7. Outputs are stored per item

For every item the run stores:

- the item ID;
- a hash of the exact request;
- the raw response, with reasoning, finish reason and token counts;
- every tool, simulator, search and judge exchange;
- the verdict.

Responses are matched to items by ID and request hash, never by position. Before a result is merged, CI recomputes the score from the stored verdicts and re-scores the stored responses. With an LLM judge it re-judges a sample, with a limit set from the judge's measured agreement with itself. No person is in this loop. Where a benchmark asks that its items not be republished, the public copy holds IDs and hashes.

**Gate.** The record carries the digest of the stored outputs. A cell whose outputs can no longer be retrieved leaves the table.

## 8. Every cell shows where it came from

Each cell shows its source:

- **Measured:** an evaluation record written by the runner.
- **Imported:** another team's run whose stored responses pass our re-scoring. It is shown below Claimed and never ranked until it is replayed through the runner.
- **As published:** a publisher's number, with document and version, in a separate column.

Each measured cell also shows its level:

- **Claimed:** a complete report run, re-scored by CI.
- **Reproduced:** a second full run by a different person or on a different machine, within the card's tolerance. At temperature 0 a new seed changes nothing, so a different machine takes the place of the Commons seed.

Reports and authorship follow Reproduced results, as in Commons. Promoted does not apply: public benchmarks are not confirmation sets.

The rest of the cell:

- Every score carries a 95% interval.
- A cell shows the mean and the count of all report runs, never the best one.
- A claim that one model beats another needs a paired test fixed in the card; inside Commons it is a decision record. Without one, models are shown as not separated.
- Cells that depend on live services are comparable only within one batch checked by an anchor model, or when the card uses a frozen snapshot of the source.

**Gate.** The generator refuses:

- a column whose cells differ in card hash or variant;
- a score without an interval;
- any run type other than report in a comparison table;
- an aggregate column that no suite card defines.

It prints the whole declared suite, with "not run" and "incomplete" in place of gaps.

## 9. Our own training data is checked

Before a report run of a model trained in Commons, a scan looks through the dataset manifests of its lineage for the benchmark's canary strings and for exact or near-exact copies of its items. When hits exist, the score on clean items is shown next to the full score, and above the threshold the cell leaves comparisons. For benchmarks released in dated batches, only items published after the base model's cutoff count as clean. Paraphrases and synthetic copies are not detected, and the standard says so rather than implying otherwise.

**Gate.** The scan result and the manifests it covered are part of the record.

## 10. Budget and safety

The counting proxy meters every paid call, failed ones included, against the budget in the admission record and stops the run at the limit. Model-written code runs only in an environment that the runner has checked first. Keys come from the environment only.

**Gate.** The proxy stops the run at the budget limit. The runner refuses to start model-written code in an environment that fails its check.

## Failure modes this standard is designed to catch

Each row is a failure seen in practice, in published tables or in audits of our own harnesses. Each is easy to make and hard to see in a finished table.

| Failure mode | Rule |
|---|---|
| One benchmark judged by different models across rows | 4 |
| A diagnostic run with a reduced output limit reported in place of the main run | 2, 8 |
| Two versions of a model under one name | 3 |
| Publisher-reported and measured numbers in one column, told apart only by a note | 8 |
| Set sizes quoted for the wrong subset or release | 2 |
| Numbers taken from unmerged code, including a zero no control run ever checked | 1, 6 |
| Answers the judge failed to grade counted as incorrect | 5 |
| Harness code that turns a judge, search or sandbox failure into zero points | 5 |
| A sample-limited run flagged as complete | 5, 8 |
| Reasoning returned inside the answer field | 3 |
| One failed generation shifting every later answer onto the wrong item | 7 |
| A scorer that passes on one machine and returns zeros on another | 6 |
| The best of several runs reported as the score | 8 |

## Order of rollout

1. The runner with queue admission and evaluation records.
2. Benchmark cards and model specifications that the harness and the runner read.
3. The counting proxy and per-item stored outputs.
4. The server gate and the smoke runs.
5. The table generator and CI re-scoring.
6. The differential test as the entry condition for a harness.

The first three already give most of the norm: no number without a record, no record without the card's settings, no score without the answers behind it.
