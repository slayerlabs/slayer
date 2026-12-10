# How to Run Scientific Experiments in ML

Dec 8, 2026 · @Kacper Wikiel

## The method in one paragraph

Keep a baseline you trust. Change one thing at a time. Measure the change on evals whose noise you have measured. Adopt it only if it beats the baseline by more than the noise and by more than the gain that would justify its cost, and write that rule down before you see the result. Anything else means the baseline stays.

This is how open labs that publish their process actually work: AI2 (OLMo, DataDecide, Signal and Noise), Hugging Face (SmolLM, the Smol Training Playbook), Google (the Deep Learning Tuning Playbook), Anthropic (statistics for evals) and the speedrun community (modded-nanogpt). The guide is for anyone deciding what goes into a training recipe: data mixes, schedules, SFT, preference tuning, RL, evaluation.

Why it matters: almost every decision in ML is made from small, noisy experiments, and most differences in published tables are a handful of questions. Hugging Face reports that ablations and debugging cost more than half of the SmolLM3 project, and some promising small-scale ablations did not hold at scale. A method that doesn't control noise turns that budget into confident mistakes.

What this guide is not: a philosophy of science. Arguing a thesis against an antithesis settles nothing. The useful part of Platt's "strong inference" survives as one question you ask of every experiment: which outcome would make you decide differently?

## 1. Before any experiment

If no result would change what you do next, don't run the experiment. Settle three things first.

1. **The decision.** Name what the result will change: what goes into the recipe, where GPU hours go, how a number gets reported. "Learn more about X" is fine for exploration, but write down which follow-up each outcome would trigger.
2. **The baseline.** Use your current recipe, trained and evaluated by you, with its noise estimated. Numbers from a paper are not a baseline: their harness, prompt format and data differ from yours.
3. **Whether it's worth running.** Estimate the cost of the run, the gain you'd need to adopt the change, and whether your evals can detect that gain at all (sections 2 and 4). If they can't, enlarge the eval or skip the run.

Google's tuning playbook suggests spending most of your time on exploration (understanding the problem) and little on exploitation (squeezing out the final number). In practice that means many cheap experiments that answer one question each, not a few expensive ones that change everything at once.

## 2. Evals first: know your noise

Before comparing anything, check that your evals can tell the arms apart. Noise has four sources, and you need an estimate of each one that applies.

| Noise source | How to measure it | Cost | When |
| --- | --- | --- | --- |
| Step noise | Std. dev. of the score across the last 5–10 checkpoints of one run (detrend first if the score is still moving) | Free | Always. This is AI2's definition of noise in *Signal and Noise* |
| Seed noise | Same config, different seed (data order, init); compare final scores | One extra run per arm | Before any change enters the recipe. DataDecide used 3 seeds per config |
| Sample noise | Standard error from the number of questions: √(p(1−p)/n) | Free | Always; report n next to every score |
| Clustered noise | Clustered standard error when questions come in groups (same passage, same problem in several languages) | Free | Grouped evals; Anthropic found it can be over 3× the naive SE |

**Signal** is how far apart different models score on the eval. An eval with low signal-to-noise can't support decisions; drop it from the decision set. SmolLM3 dropped SIQA as too noisy.

**At small scale, prefer continuous metrics.** Use loss or bits-per-byte, the log-probability of the correct answer, or cloze scoring (pick the answer with the highest length-normalised log-probability). AI2 found these have better signal-to-noise than accuracy and predict larger-scale rankings better. Small models are bad at the A/B/C/D format, so letter accuracy mostly measures format.

**Validate the harness.** Reproduce a published score for a known model with your own harness before trusting it on yours. Prompt format, answer extraction and normalisation routinely move scores by several points.

**Read generations.** For any generative eval, look at 20 raw outputs per arm. Aggregate numbers hide formatting failures, truncation and wrong extraction.

## 3. Designing the experiment

An ablation changes one thing relative to the baseline and keeps everything else identical. If an experiment changes two things and wins, you can't tell which one did it.

**Sort every setting into three lists** (Google's tuning playbook):

- **Scientific variable:** what you are measuring the effect of, e.g. the data mix in the decay phase.
- **Nuisance variables:** settings that must be tuned separately for each arm to make the comparison fair. Learning rate is the usual one. SFT on teacher outputs and GRPO have different optimal learning rates, so comparing them at one shared rate mostly measures which method that rate suits.
- **Fixed variables:** frozen to save compute. Each one limits the conclusion: "at this model size, this run length, this learning rate".

**Freeze and record everything else.** That means the starting checkpoint, data rows and their order, step count, eval version and decoding settings. Different data order alone is enough to confound a comparison.

**Add a calibration arm when the effect is expected anyway.** Decaying the learning rate always lowers loss, so "decay vs constant LR" tells you nothing new. It does tell you how large the schedule effect is, which you need to interpret the real test: "decay on new data vs decay on old data".

**Derisk in sequence.** Test a change against the baseline. Fold winners into the baseline, then test the next change against the new baseline. If compute allows, run leave-one-out ablations on the final recipe to check that every component still pulls its weight. Hugging Face's rule: never change anything unless you've tested that it helps, including library upgrades.

## 4. Sizing: how many questions and seeds

To reliably detect a gain of δ, the standard error of the difference must be about δ / 3.2 or smaller. That's 2.33 for a one-sided test at p < 0.01, plus 0.84 for 80% power.

**Always compare paired.** Score both arms on the same questions and analyse the per-question differences. The standard error of the difference is then about √(d/n), where d is the share of questions on which the two arms disagree. That is usually far smaller than comparing two independent averages.

Half-width of the 95% interval on the difference between two arms (accuracy near 50%):

| Questions (n) | Independent sets | Paired, d = 0.15 |
| --- | --- | --- |
| 200 | ±9.8 pts | ±5.4 pts |
| 500 | ±6.2 pts | ±3.4 pts |
| 1,000 | ±4.4 pts | ±2.4 pts |
| 2,000 | ±3.1 pts | ±1.7 pts |
| 5,000 | ±2.0 pts | ±1.1 pts |

**Add training noise when you have seeds.** With k seeds per arm, the variance of the difference is roughly the eval variance plus 2σ²\_seed / k. Bootstrap jointly over seeds and questions to get the interval. RL runs vary a lot from seed to seed; budget at least 3 seeds before adopting an RL change.

**Worked example.** OLMo 2 chose its mid-training mix using GSM\*, 200 questions from GSM8K. One question is 0.5 points there. Its table shows decay alone moving GSM\* from 28.5 to 27.0: that's 3 questions in one run per side, well inside the noise. Adding math data moved it to 52.0: that's 50 questions, a real effect. The 200-question set was fine for spotting the 25-point effect and useless for anything under about 5 points.

**Two practical consequences:**

- A 2-point decision on accuracy needs on the order of 1,000+ paired questions. If you don't have them, use a continuous metric (log-prob of the correct answer) or accept a larger δ.
- "No significant difference" on 200 questions is not evidence that there is no effect. It means the test was too small to tell.

## 5. The decision rule, written before the run

Write the rule into the experiment card before the run starts. Deciding after seeing the numbers is how noise becomes a finding.

Let Δ = change − baseline, measured on paired per-question differences.

| The change is meant to… | Adopt it when | Example |
| --- | --- | --- |
| Improve quality | Δ ≥ δ **and** a one-sided test gives p < 0.01 (Δ > \~2.3 SE) | New data mix, extra RL stage |
| Save cost (speed, memory, cheaper data) | The lower end of the 95% interval for Δ is above −δ (non-inferiority) | Faster kernel, smaller teacher, shorter run |
| Anything else | Not adopted: the baseline stays |  |

This mirrors real practice. A new modded-nanogpt speedrun record must show p < 0.01 across enough run logs. OpenAI's parameter-golf additionally requires a minimum improvement of 0.005 nats, however many runs support a smaller one. Hugging Face accepts a change that doesn't improve quality if it gives a real benefit (speed, memory, stability) without hurting performance beyond set limits.

**Set δ from cost, not from the data.** Ask how many points would justify the extra GPU hours, engineering time or complexity. A change that adds a pipeline stage needs a bigger δ than a one-line config change.

**Say what an inconclusive result means.** "Not adopted" is not "doesn't work". If your prior is strong and the result is borderline, add seeds or questions once, under the same rule. Don't keep adding runs until the p-value crosses the line.

**Write a primary metric and guardrails.** One metric decides. Guardrails (general evals, loss on held-out web text, response length) may only veto: a change that wins on math but degrades general modelling beyond its noise is not adopted as is.

## 6. Cheap screens, integration tests, and scale

Run experiments in two tiers. Many cheap screens narrow the candidates; a few expensive integration tests confirm the winners.

1. **Screen.** Use short runs that isolate one candidate. OLMo 2 tested data sources with microanneals: short decays on roughly 50% candidate data and 50% web. 19 of them cost less than three full anneals. Olmo 3 compares 5B tokens of candidate plus 5B web against 10B of web alone, both with the same schedule, so the difference measures the data and not the decay.
2. **Integration test.** Run the full stage with the winners, then a quick SFT, to check the gain survives post-training. Olmo 3 calls this checking post-trainability.
3. **Adopt** only after the integration test passes the same decision rule.

**Small results transfer imperfectly.** In AI2's DataDecide, ranking 25 corpora at a single small scale (150M) predicted the ranking at 1B in about 80% of pairwise decisions. Scaling-law methods didn't beat that simple baseline. So roughly one decision in five made at small scale is wrong at the target scale.

**Rule of thumb from Hugging Face:** if something hurts at small scale, rule it out for large scale. If it helps, train long enough to check it extrapolates before adopting it. Hyperparameter results are especially fragile. OLMo 2 found that curves for two peak learning rates crossed only well past 200B tokens, so a short run can point the wrong way.

**State the scope of every conclusion:** model size, token budget, and the fixed variables. Moving to a new scale is a new experiment.

## 7. Reading results

**When a result surprises you, look for a bug before an explanation.** Check the data, the loss mask, the tokenizer and chat template, eval extraction, and checkpoint loading. Then read raw generations. Olmo 3 found that chat-template tokens in mid-training data made the base model emit them at eval time, dropping GSM8K from 49.4 to 0. Writing the same template as plain text avoided the drop. A result that large and that mechanical is trustworthy from a single run.

**Collect cheap diagnostics on every eval run.** They tell competing explanations apart without extra experiments:

| Diagnostic | What it separates |
| --- | --- |
| pass@1 vs pass@k (large k) | Sharpening answers the model could already reach vs adding new ones |
| Lenient answer parsing or a judge vs strict extraction | Real gain vs format fix |
| Training-pool vs held-out score | Learning vs overfitting or reward hacking |
| Response length | Real gain vs longer answers (common after DPO) |
| Loss on general held-out text | Gain in one domain vs damage elsewhere |

**Reading other people's tables:**

- Convert every difference into units: questions out of n, runs per arm. A 2.5-point gap on 200 questions is 5 questions.
- Check whether the comparison changed one thing. Many published ablations change data, schedule and length together.
- Separate "the numbers support this" from "the numbers don't contradict this". Authors often report heuristics they adopted on a small budget as findings.
- Treat results from other scales as a prior on the direction of an effect, not its size.

**Common traps:**

- Selecting on the same eval you report. Picking the best of several noisy variants inflates its score.
- Comparing numbers from different eval suites, prompt formats or harnesses.
- Training on eval data. Decontaminate (n-gram overlap) and report how much was removed.
- Stopping a run or adding seeds based on the interim result.
- Reporting a mean over many evals that hides one large regression.

## 8. Recording: the experiment card

Keep one card per experiment: a GitHub issue, a doc or a tracker entry. Fill the top part before the run and the bottom part after it, including when the result is negative or inconclusive. Negative results stop the next person from repeating the run.

```markdown
## Before the run
Question / decision:     what changes depending on the result
Baseline:                checkpoint, recipe, its eval scores + noise
Change (scientific var): the one thing that differs
Nuisance vars:           what is tuned per arm, and how (grid, budget)
Fixed vars:              what is frozen (= scope of the conclusion)
Arms:                    incl. calibration arm if the effect is expected
Evals:                   primary metric, guardrails, n, paired?
Noise estimate:          step / seed / sample / clustered
Decision rule:           δ = __, p < 0.01 one-sided (or non-inferiority)
Prediction:              what you expect, written now (date)

## After the run
Result:                  Δ with 95% CI, per metric
Diagnostics:             pass@k, lenient parsing, length, raw samples
Decision:                adopted / not adopted / one more round
Links:                   run logs, configs, eval outputs
```

**Write a prediction down.** It costs nothing, and comparing predictions with results is how a team calibrates its intuition.

**Keep a held-out set and read it once.** Make decisions on a development split. Report final numbers on a held-out split you read once, after the decisions are made. OLMo 2 chose its mix on 200 GSM8K questions and reported on the other 1,119. Tülu 3 splits its evals into development and unseen, and that split exposed overfitting to IFEval.

## 9. Worked example: a new data mix for the decay phase

The setting: a 1.7B model trained at a constant learning rate. The team wants to know whether to curate a math-heavy mix for the final decay phase. Curating it costs about two engineer-weeks. The numbers below are illustrative.

1. **Decision.** Build the curated decay mix, or decay on the current mix.
2. **Baseline.** Arm B: linear decay to 0 over 2,000 steps on the current mix, from checkpoint X.
3. **Arms.** A: constant LR, same data (calibration: how much the decay alone gives). B: baseline. C: same decay as B, curated mix. Same start, same step count, same data order wherever the mixes overlap.
4. **Variables.** The scientific variable is the mix. There's no nuisance variable to tune, since the schedule is shared. Fixed: model size, 2,000 steps, peak LR, so the conclusion holds only at this scale and length.
5. **Evals.** Primary metric: the full GSM8K test set (1,319 questions), paired C vs B. Guardrail: bits-per-byte on held-out English web text.
6. **Noise.** Step noise from the last 8 checkpoints of the constant-LR run gives bits-per-byte ±0.002. A second seed of B gives seed noise on GSM8K of about 1 point. The paired disagreement rate between B and a test variant is around 0.12. Paired SE ≈ √(0.12/1319) ≈ 0.95 points; with 2 seeds per arm, adding seed noise (√(0.95² + 2·1²/2)) brings it to about 1.4 points.
7. **Rule (written before the run).** Two engineer-weeks are worth at least 4 points, so δ = 4. Adopt C if Δ ≥ 4 and Δ > 2.33 × 1.4 ≈ 3.3, and bits-per-byte is not worse than B by more than 0.004 (2× step noise). Otherwise keep B.
8. **Prediction.** B beats A on bits-per-byte (expected). C beats B by 5–8 points on GSM8K. That's the direction OLMo 2 saw, but at a much shorter run length.
9. **Run, then read.** Suppose C − B = +6.1 points (95% CI +3.4 to +8.8) and bits-per-byte is +0.001. The rule passes. Diagnostics: lenient parsing keeps the gain, so it's not a format fix. Raw samples show complete reasoning chains.
10. **Integration test.** Run a quick SFT on top of B and C and re-measure. The gain must still pass the rule after SFT.
11. **Record.** Fill in the card's results, link the runs, and adopt the mix. Note the scope: 1.7B, 2,000 decay steps.

If the result had been +2.0 (CI −0.7 to +4.7), the answer would be "not adopted", not "doesn't work". With a strong prior, the team may run one more seed per arm under the same rule, and then decide.

## 10. Checklist

Before the run:

- [ ] The result will change a named decision
- [ ] Baseline trained and evaluated by us, with its noise
- [ ] Exactly one scientific variable; nuisance variables tuned per arm; fixed variables listed
- [ ] Evals chosen for signal-to-noise; harness validated against a published score
- [ ] Paired comparison; n and seeds large enough that SE ≤ δ / 3.2
- [ ] δ set from cost; decision rule, guardrails and prediction written on the card

After the run:

- [ ] Raw generations read; surprising results debugged before explained
- [ ] Diagnostics recorded (pass@k, lenient parsing, length, train vs held-out)
- [ ] Decision taken by the pre-written rule; inconclusive means baseline stays
- [ ] Winners pass an integration test before entering the recipe
- [ ] Card completed, including negative results; held-out set read once for the final report

## Sources

- [Signal and Noise: A Framework for Reducing Uncertainty in Language Model Evaluation](https://arxiv.org/abs/2508.13144), Heineman et al., AI2, 2025
- [DataDecide: How to Predict Best Pretraining Data with Small Experiments](https://arxiv.org/abs/2504.11393), Magnusson et al., AI2, 2025
- [The Smol Training Playbook](https://huggingfacetb-smol-training-playbook.hf.space/), Hugging Face, 2025
- [Deep Learning Tuning Playbook: a scientific approach to improving model performance](https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/scientific), Google Research
- [Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations](https://arxiv.org/abs/2411.00640), Evan Miller, Anthropic, 2024
- [modded-nanogpt speedrun rules](https://github.com/KellerJordan/modded-nanogpt), Keller Jordan et al.
- [OLMo 2 technical report](https://arxiv.org/abs/2501.00656), AI2, 2025 (microanneals, GSM\* dev split, learning-rate crossover)
- [Olmo 3 technical report](https://arxiv.org/abs/2512.13961), AI2, 2025 (integration tests, chat-template tokens in mid-training)
- [Tülu 3](https://arxiv.org/abs/2411.15124), AI2, 2024 (development vs unseen evals)
- [Strong Inference](https://www.gwern.net/doc/philosophy/epistemology/1964-platt.pdf), John R. Platt, *Science*, 1964
