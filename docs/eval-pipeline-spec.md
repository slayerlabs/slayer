# Fabryka Eval Pipeline Specification (draft)

Dec 10, 2026 · Walery Kusznirski ([@relaw](https://github.com/relaw))

Technical companion to the *Fabryka Eval Standard*. The standard says which numbers count; this document says how the pipeline checks it. Rule numbers refer to the standard. Every value in the threshold table is a default: a card may set a stricter value, never a looser one.

## Benchmark card

Fields, each with a source pointer (file and line at the pinned commit, a section of the paper, or the rule or deviation entry that sets it):

- upstream code commit and its checksum; dataset revision, split, filters and resulting n; the project's own copy of both where the licence allows;
- prompt and message format; sampling fields with values; output limit; attempts and turns;
- metric, aggregation, denominator unit, treatment of empty answers;
- judge or user simulator: dated snapshot, pinned provider, prompt, output limit, announced retirement date, measured self-agreement rate;
- live dependencies: search, external APIs, websites, the blocklist that keeps the benchmark's answers out of reach of web tools, and a health probe for each;
- closed list of model failures;
- where model-written code executes (during generation, during scoring, or both) and what that environment needs from the authors' setup: network, user, capabilities;
- retries per stage, the limit on unscorable items, wall-clock safeguards and whether the benchmark's own protocol scores timeouts;
- deviations from the authors, with every patch and its checksum;
- item IDs that cannot be scored for any model, scored as the authors score them;
- smoke subset IDs, empty-agent value and known-success sources;
- paired test for comparisons and the rounding of displayed scores;
- named variants (calibration, text-only, smaller context), each with its own item list and hash;
- thresholds that differ from the defaults below.

**Card hash.** Computed over the normative fields only: everything that changes what is sent or how it is scored. Source pointers, notes and dates are outside it. A suite digest is the hash of the sorted card hashes in the suite. CI checks that every source pointer resolves and, for constants (temperature, output limit, judge name), that the value at the pointer equals the card's value.

**Fast-proxy card.** Derived from a full card, which it references by hash. It adds the selection method (stratified random with a published seed, or a selection that maximises agreement with the full set), the frozen item list, and the agreement measured on reference models: rank correlation and mean absolute score gap against the full set. Both must pass their thresholds. When the selection optimises agreement, agreement is measured on reference models that the selection never saw. A proxy whose parent card changes is stale until its agreement is measured again.

## Model specification

Weights revision; chat template and tokenizer hashes; tool-call and reasoning parsers; context length; reasoning mode and reasoning budget; whether reasoning is returned to the model's history in multi-turn and tool-calling use, with the model card pointer; precision or quantization; serving software and version; serving flags that set sampling defaults (in vLLM, `--generation-config` and `--override-generation-config`); default system prompt.

A checkpoint inherits its parent's specification and changes only the weights revision. The runner checks that the chat template and tokenizer at that revision match the hashes and refuses the job if they do not. A change of template, parser, precision or context length needs a new specification. The registry refuses a model name already bound to a different specification hash. Harness commits must be reachable from the main branch.

## Server gate and fingerprint

Before the first item: the model listing contains the model; the served context covers the card's longest prompt plus its output limit, so the server never rejects the limit or shortens it silently; for a model with a reasoning mode, a probe returns reasoning in its own field and the content holds none of the template's reasoning markers; every sampling field is sent explicitly, or recorded as `not_settable` together with the stored rejection the provider returned for a probe that set it; one call succeeds through each judge, simulator and search path in the card. A model with a smaller context runs a separate card variant. Content the benchmark's output format asks for, such as an explanation before the answer, is the answer and goes to the judge unchanged.

**Fingerprint.** The model listing, the serving software version, and the outputs of eight fixed probe prompts sent one at a time at temperature 0, compared on their first 32 tokens. Sending probes one at a time removes batch effects; one disagreeing probe is tolerated for the numerical nondeterminism that remains across restarts. A fingerprint matches when the listing and version are equal and at least seven of eight probes agree. For third-party APIs the fingerprint is taken at the start and at the end of the run; a mismatch makes the run incomplete.

## Item states and the counting proxy

| State | Examples |
|---|---|
| scored | a verdict from the scorer |
| model failure | wrong answer; empty answer; malformed tool call; refusal; stop at the token or turn limit; context overflow, recognised from the server's error message, not its status code; timeout only where the benchmark's protocol scores it |
| infrastructure error | a generation that returned no response; any other non-success from the model server, judge, simulator, search or sandbox; a judge reply that does not parse; a scorer exception; a wall-clock safeguard; an item run while a dependency's health probe was failing |
| unscorable | an item still in infrastructure error after the card's retries; counted as incorrect and listed by ID next to the score |

Retries repeat only the failed stage. A generation with no response is generated again; an agentic trajectory cut by a killed sandbox has no complete response, so the item is generated again from the start. A failed judge call, a scorer exception or a sandbox failure at scoring runs that stage again on the same stored response. A share of empty answers above the threshold is annotated in the cell; a parser that swallows answers is caught earlier, by the server gate. The proxy probes every live dependency before the run, after it and at a fixed interval. It meters every paid call, failed ones included, and stops the run at the admission budget.

**Fault-injection test.** Run once when a harness enters and on every change to it: a killed sandbox container, an exception raised inside the scorer and a 500 from the judge must each produce an infrastructure error for that item and leave every other item's verdict unchanged.

## Stored outputs and re-scoring

Per item: item ID, request hash, raw response with reasoning, finish reason and token counts, every tool, simulator, search and judge exchange, verdict, state. Written as the run goes, before scoring. A periodic CI job checks that every digest referenced by a table still resolves.

Before merge CI recomputes the score from every stored verdict and must match it exactly, then re-scores the stored responses with the scorer at the recorded commit. A deterministic scorer must return the same verdict on every item. With an LLM judge, 50 stored items are judged again; the run fails when more verdicts differ than a limit set as the count exceeded with probability below 1% at the judge's self-agreement rate. That rate is measured when the judge enters a card, by judging 200 stored responses twice.

## Statistics

- **Interval.** 95%. Wilson for a single run of a per-item pass/fail metric. Otherwise bootstrap (10,000 resamples) over the unit the denominator counts, items or tasks with all their attempts and turns, with repeated runs nested inside each unit.
- **Paired test.** Fixed in the card before any run: exact McNemar for one attempt per item with a pass/fail verdict, paired bootstrap over units otherwise. The family of comparisons is the one declared in the claim card before the runs; p-values are Holm-adjusted across that family.
- **Reproduced.** Two report runs of the same specification and card agree when the paired test does not separate them at p < 0.05 and their difference is at most 3 points.
- **Calibration tolerance.** Used where only a published score exists and no per-item pairing is possible: the greater of 3 points and 1.96 times the standard error of the difference between the two scores.
- **Rounding.** The generator stores full precision and displays scores at the card's rounding, one decimal by default. Reports quote the displayed value.

## Calibration

1. Differential test, mandatory: on the same stored responses the authors' unmodified scorer and ours agree on every item not covered by a listed deviation, and differ on covered items in the stated direction; for 20 items the requests built by both are identical apart from the model name.
2. Where the authors publish a score for an open-weights model with a complete protocol, one reproduction with their code at the pinned commit, within the calibration tolerance.
3. A model publisher's score is used only when the publisher states sampling, attempts, metric and denominator; otherwise the card lists the missing fields and the publisher's number stays as published.

Every attempt is kept. A gap is closed only by a change the authors' code or paper supports.

## Judges and simulators

- Successor judge: a new card version; the stored responses behind every number in a table are judged again; agreement between old and new judge goes into the new card; numbers that could not be judged again leave the table.
- Successor simulator: a new card version; affected columns are re-run.
- Cheaper judge (fast proxy and trial only): measured on at least 300 stored responses, at least 100 from each of two or more models, one of them small; verdict agreement at least 95% overall and score difference at most 2 points for each model.
- CI fails 60 days before an announced retirement date of a judge or simulator in an active card.

## Contamination scan

Exact copies and near-exact copies, defined as a shared window of 50 normalised tokens (lowercased, whitespace and punctuation collapsed), over prompts and reference answers, plus the benchmark's canary strings. Base-model data is recorded as unknown. For benchmarks released in dated batches, items published on or before the base model's cutoff date are also treated as not clean. When any items are not clean, the score on clean items is shown next to the full one. Above 1% of items hit by the scan, or with no clean items left, the cell leaves comparisons.

## Live dependencies

Cells that depend on live services are compared within one batch. Each batch starts and ends with the same anchor model; when the paired test separates its two runs, the batch is marked as drifted. Where the benchmark allows a frozen snapshot of the source, the card uses it and cells are comparable across batches.

## Lineage counter

The record lists the fast-proxy and trial evaluations of the benchmark in the model's lineage and the item IDs they touched. When at least 100 items remain untouched, the cell shows the score on them; otherwise it shows only the count.

## Execution environment

Before model-written code runs, at generation or at scoring, the runner checks that environment against the card's declaration and refuses to start when it finds anything beyond it:

- network access other than the declared one (a benchmark whose authors install packages during the task, such as SWE-bench, declares public network);
- the container runtime's socket, privileged mode, host namespaces, devices, mounts from the host, or capabilities beyond the declared ones (running as root inside the container is allowed when declared);
- reference solutions or hidden tests reachable from it; tests that are part of the task's repository are part of the task;
- an environment variable whose name is on the known-keys list or whose value matches a known key prefix.

Hidden tests and reference solutions enter the scoring environment only after the model's code has finished. Services started by a harness listen on 127.0.0.1, checked by the smoke run from the socket list. A benchmark whose official judge needs elevated privileges is scored on a disposable machine that holds no keys. CI scans records and logs for the values of known keys.

## Evaluation record

Model specification and fingerprint at start and end; card hash and variant; harness commit and patch checksums; run type; requested and scored item IDs; score, interval, metric and denominator; counters (infrastructure errors, unscorable, empty, truncated, context overflow, reasoning leaks); smoke results; scoring machine architecture, CPU and worker count; digest of the scoring image or lock file; digest of stored outputs; cost; start and end time; lineage counter; contamination scan result and the manifests it covered. Claim level and waivers are not fields: they follow from the re-scoring, replay and waiver records that point to it.

**Waiver record.** Points to an evaluation record; holds the trigger, the cause found and the handle of a maintainer who is not the run's author. Waived cells are footnoted in every table.

## Thresholds

| Item | Default |
|---|---|
| Smoke subset | 20 items |
| Known-success band | 100% with a deterministic scorer (apart from listed defects), 95% with an LLM judge |
| Known-fail band | equal to the card's empty-agent value |
| Blocking triggers | smoke result outside its band; score identical, at full stored precision, to the same model's score on a benchmark with a different item set |
| Annotating triggers | score at either end of the metric's range; score at or below chance or the empty-agent value; more than 5% empty answers; more than 5% cut at the output limit |
| Retries per stage | 5 |
| Unscorable items | at most 1% of items for a complete run |
| Judge self-agreement measurement | 200 responses judged twice |
| Fast proxy, minimum agreement | rank correlation 0.9 and mean absolute score gap at most 3 points, on at least five reference models |
| Held-out score in a cell | at least 100 untouched items |
| CI re-judging sample | 50 items |
| Cheaper judge | 300 responses, at least 100 from each of two or more models, one of them small; 95% agreement; 2 points per model |
| Retirement alert | 60 days |
| Contamination | 50-token window; cell leaves comparisons above 1% of items |

## Example card: Humanity's Last Exam, no tools

From the authors' repository at a pinned commit and their paper, at a pinned dataset revision, since the set changes in dated releases.

- **Prompt.** Their system prompt and message format. The prompt asks for an explanation, an answer and a confidence in one message; that whole message is the answer and goes to the judge unchanged. A reasoning channel, if the model has one, does not.
- **Sampling.** Temperature 0, sent explicitly, as the README and the paper state; the script's API call leaves the parameter commented out. A model that rejects temperature 0 is recorded as `not_settable` with the stored rejection. The authors send no other sampling field, and provider defaults differ, so the card sets top-p to 1 and every penalty to 0 under a deviation entry.
- **Output limit.** One limit for every model in the column, 8,192 tokens. The README recommends no less for reasoning models and says the authors used the maximum available; applying the same floor to every model is a deviation, kept so that the column has one configuration. A model whose context cannot hold the longest prompt plus this limit runs a separate variant.
- **Judge.** Their judge prompt and structured-output schema unchanged. Their judge model is retired by its provider, so the card names a successor under rule 4, with the authors' fixed judge output limit of 4,096 tokens rechecked for it.
- **Text-only variant.** Models without image input answer the text-only questions, as in the paper. The variant has its own item list, denominator and column.

**Item states.** A generation that fails returns nothing in the authors' script; here it is an infrastructure error and is generated again. A missing judge verdict is printed as a request to rerun the judge; here the judge call runs again on the stored response. An item still failing after the retries is unscorable and counts as incorrect, which matches the authors' accuracy, since their denominator is the full split.

**Deviation table.**

| Authors | This card |
|---|---|
| No temperature sent | Temperature 0 sent, `not_settable` where rejected |
| No other sampling fields sent | Top-p 1, penalties 0 |
| Floor of 8,192 recommended for reasoning models | 8,192 for every model in the column |
| No text-only filter; denominator is the full test split | Text-only variant with its own denominator |
| Failed generations and missing verdicts left in the denominator without retry | Retried per stage; unscorable after retries, counted as incorrect |
| Wald interval from the accuracy already rounded to two decimals | Wilson interval from the unrounded count |
| Calibration error skips the last, highest-confidence bin and covers judged items only | If reported: all bins, unscorable items listed |
| Retired judge | Named successor |

An output limit below the authors' recommendation, or a different judge, makes a different benchmark with its own column.
