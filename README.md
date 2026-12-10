# ViHSD Baselines and Adversarial Attacks

[Research proposal](project_proposal.md) — updated 10 December 2026.
Four clean baselines, validation-selected attacks and sampled-test evaluation
are complete (seed 42). Qwen3-14B NF4 4-bit generates candidates; three people
reviewed GPT-6.1 Sol suggestions for all **2,356 validation paths** and **5,142 test
paths**. A fixed two-of-three vote yields **1,003 accepted test variants from
113 sources**. Agreement, ASR, source-weighted F1 and cross-classifier transfer
have been analyzed. Labels remain consensus decisions before adjudication.

## Baseline results

Values are percentages. Encoder checkpoints were selected by the highest validation
macro-F1 across 10 epochs; SVM has no epoch.

| Model | Selected epoch | Validation macro-F1 | Test macro-F1 | Test accuracy |
|---|---:|---:|---:|---:|
| Linear SVM | — | 62.59 | 61.83 | 86.72 |
| PhoBERT-base | 3 | 67.46 | 64.10 | 87.53 |
| ViSoBERT | 1 | 68.33 | 66.67 | 87.46 |
| XLM-R-base | 5 | 66.22 | 64.90 | 85.72 |

Metrics come from local `artifacts/baselines/<model>/metrics.csv` files.
Full validation/test results are recorded in
[the proposal](project_proposal.md#61-clean-baselines). Raw artifacts remain ignored
by Git. These are single-seed clean scores, without confidence intervals; they do
not measure adversarial robustness. ViSoBERT has the highest validation macro-F1
in these runs; this does not establish an adversarial robustness ranking.

## Latest validation results

At Q=90, G=90 and beam=5, each cell counts sources with at least one prediction
flip out of 30 correctly classified validation sources. These are automatic,
untargeted flips before the human-review filtering reported below.

| Classifier | C | W | S | MIX |
|---|---:|---:|---:|---:|
| SVM | 8/30 | 12/30 | 10/30 | 18/30 |
| PhoBERT | 13/30 | 10/30 | 11/30 | 15/30 |
| ViSoBERT | 8/30 | 10/30 | 7/30 | 15/30 |
| XLM-R | 9/30 | 5/30 | 13/30 | 19/30 |

Each model completed **360 searches** and produced **19,440 aggregate Q/G rows**.
The four runs contain 108 distinct source IDs; no source belongs to all four
30-source samples, so these ASRs do not establish a robustness ranking across
classifiers. All searches with usable first-round candidates completed their
second-round parent expansions; 87/1,440 searches stopped with no first-round
children. No search reached Q=90.

| Classifier | Attack progress duration | Actual LLM calls | Distinct flipping paths |
|---|---:|---:|---:|
| SVM | 2:56:11 | 939 | 601 |
| PhoBERT | 3:45:48 | 972 | 693 |
| ViSoBERT | 3:28:18 | 966 | 700 |
| XLM-R | 3:54:01 | 928 | 579 |

After deduplication across classifiers: **2,307 source/variant pairs and 2,356
edit paths** from 62 source IDs. The full input is available at
`artifacts/annotations_validation/judge_inputs.csv`. The three corresponding annotator CSVs
now contain human-reviewed decisions, including SOURCE_LABEL_ERROR.

Q=55/G=80 preserves all 48 full-budget source-level flip counts on these samples,
but removes 253 distinct flipping paths. This is a retrospective observation,
not the selected test configuration. Test settings below use human-reviewed ASR
over the complete saved grid. At MIX beam 5, human-reviewed ViSoBERT successes
increase from 9/28 at Q=55/G=80 to 10/28 at Q=G=90 despite unchanged raw flips.

The Vietnamese ACL-style draft is [main.tex](artifacts/paper/main.tex), with
[references.bib](artifacts/paper/references.bib) and a built
[main.pdf](artifacts/paper/main.pdf). The draft includes figures and case studies alongside the result tables.
The main text stays within eight pages; detailed beam, budget, pool and cost tables
are in an appendix after the references.
Artifacts remain local and ignored by Git.

## Human-review results

Three people checked and edited GPT-6.1 Sol suggestions for all **2,356 paths**.
These are human-reviewed decisions before adjudication, with LLM assistance.

| Decision | Fleiss κ | 95% CI |
|---|---:|---|
| Candidate label | 0.850 | [0.769, 0.913] |
| Validity | 0.733 | [0.594, 0.851] |

Intervals use 2,000 source-cluster bootstrap resamples over 62 source IDs, seed 42.
UNSURE and SOURCE_LABEL_ERROR count as categories. Agreement is not accuracy.

A fixed **2/3 YES vote on the exact path** accepts **366 paths**, representing
**360 source/variant pairs from 37 sources**. Separately, 11 sources receive at
least two SOURCE_LABEL_ERROR votes and are excluded from both ASR counts and
denominators. At Q=G=90 and beam=5, MIX gives:

| Classifier | Excluded sources | Raw ASR | Valid ASR |
|---|---:|---:|---:|
| SVM | 3 | 15/27 (55.56%) | 8/27 (29.63%) |
| PhoBERT | 2 | 13/28 (46.43%) | 11/28 (39.29%) |
| ViSoBERT | 2 | 13/28 (46.43%) | 10/28 (35.71%) |
| XLM-R | 4 | 17/26 (65.38%) | 11/26 (42.31%) |

Each source counts at most once per condition. Only the 62 sources producing
flipping paths were reviewed; 46 of the 108 sampled sources have no path in the
annotation pool and have not had their source labels audited. These are
descriptive ASRs with incomplete source-label audit coverage, not full-validation
macro-F1 or a robustness ranking across classifiers.
See [proposal §6.4](project_proposal.md#64-codex-assisted-annotation).

## Selected test search settings

For each classifier, select one `(beam, Q, G)` shared by C/W/S/MIX from all
**4,860 saved triples**: beam ∈ {1,3,5}, Q=1…90 and G=5,10,…90. Maximize mean
valid ASR across the four modes; break ties by smaller G, then Q, then beam.
The three displayed budget landmarks are summaries, not the selection space.

| Classifier | Beam | Q | G | Validation MIX ASR |
|---|---:|---:|---:|---:|
| SVM | 5 | 43 | 80 | 8/27 (29.63%) |
| PhoBERT | 3 | 38 | 60 | 11/28 (39.29%) |
| ViSoBERT | 5 | 52 | 90 | 10/28 (35.71%) |
| XLM-R | 3 | 29 | 50 | 11/26 (42.31%) |

Each selected triple retains the per-mode valid success counts from beam=5,
Q=G=90. Selection optimizes source-level ASR, not pool size; G is a generation
budget proxy, not measured runtime. Saved prefixes share trajectories.

Freeze these search settings before test, keeping Qwen3-14B NF4 4-bit, prompts,
filters, seed 42, five candidates per call and at most two rounds. Budgets can
stop a search before round two is fully expanded. Do not retune on test.
The small validation samples and pre-adjudication votes limit generalization;
the test run samples 30 correctly classified sources per label (90 per classifier)
from the original 6,680-row test split, using seed 42. Sources are sampled before
attack and are not replaced when a search fails. Within a classifier, all four
modes use the same 90 sources; different classifiers can have different sources.
All four test attacks, full-pool human review and classifier-transfer evaluation are complete. See [proposal §6.5](project_proposal.md#65-cấu-hình-tìm-kiếm-cho-test).

## Run the test attacks

Each classifier runs its selected triple above, with **360 searches**
(90 sources × four modes × one beam) and four final Q/G summary rows. These are
attacks on a sampled test subset, not all 6,680 test sources.

| Classifier | Notebook |
|---|---|
| SVM | [attack_test_svm.ipynb](scripts/attack_test_svm.ipynb) |
| PhoBERT | [attack_test_phobert.ipynb](scripts/attack_test_phobert.ipynb) |
| ViSoBERT | [attack_test_visobert.ipynb](scripts/attack_test_visobert.ipynb) |
| XLM-R | [attack_test_xlmr.ipynb](scripts/attack_test_xlmr.ipynb) |

Kaggle outputs go to `/kaggle/working/artifacts/attack_test/<model>/`;
validation outputs stay in their existing folders. Send **every prediction-flipping
path** to annotation, retaining the full edit history. There is no top-one or
maximum-margin cutoff. After review, retain all distinct valid successful
variants, with their paths and generating conditions. Failures stay in the ASR
denominator; do not retune or replace sources based on test results.
The completed human-reviewed test results are summarized below.

## Human-reviewed test results

The 90-source samples per classifier contain **325 distinct source IDs**. Their
raw flipping pool has **5,142 paths**, **4,989 source/variant pairs** and **177
sources**. Three human-reviewed files cover the full pool. Fleiss κ is **0.750**
(95% CI [0.690, 0.812]) for candidate labels and **0.594** ([0.505, 0.680]) for
validity, using 2,000 source-cluster bootstrap resamples, seed 42.

The two-of-three rule accepts **1,039 paths**, or **1,003 distinct variants from
113 sources**, and flags **22 distinct source IDs** as SOURCE_LABEL_ERROR.
The export has **1,164 provenance rows** because one accepted path may succeed
under several model/mode conditions. The remaining 148 sampled sources without
flipping paths have no source-label review; they stay in the ASR denominator.

| Classifier | Remaining sources | Valid ASR C | W | S | MIX | MIX macro-F1 |
|---|---:|---:|---:|---:|---:|---:|
| SVM | 87 | 28.74% | 10.34% | 18.39% | 33.33% | 65.42% |
| PhoBERT | 82 | 32.93% | 8.54% | 13.41% | 37.80% | 59.89% |
| ViSoBERT | 83 | 22.89% | 4.82% | 3.61% | 31.33% | 66.36% |
| XLM-R | 82 | 17.07% | 3.66% | 6.10% | 25.61% | 73.30% |

Post-attack F1 gives each source total weight one across its distinct accepted
successful variants and retains the clean original for failed attacks. Clean F1
is **100% on these sampled correctly classified sources**, not the full-test
baseline score. MIX has the highest valid ASR and largest F1 decrease within each
model's sample. Different source samples and budgets prevent a general robustness
ranking across classifiers.

For MIX, transfer ASR ranges from **40.00% to 77.27%** over the twelve ordered
classifier pairs, with **14–25 eligible source IDs per pair**. For example,
ViSoBERT-targeted variants transfer to XLM-R on **17/22 sources** and SVM-targeted
variants transfer to PhoBERT on **13/18**. Transfer counts each successful source
once, conditional on the receiving classifier also predicting its original
correctly. These are descriptive, single-seed results before adjudication; no ASR,
F1 or transfer significance tests have been performed.

## Run on Kaggle

Start a Kaggle session with GPU and Internet enabled. Accept the access conditions
for [ViHSD](https://huggingface.co/datasets/uitnlp/vihsd) and attach a Hugging Face
read token to the notebook as a Kaggle secret named `HF_TOKEN`.

Push the project source to GitHub, then open the notebook for your baseline
in VS Code.

- [Linear SVM](scripts/train_svm.ipynb)
- [PhoBERT](scripts/train_phobert.ipynb)
- [ViSoBERT](scripts/train_visobert.ipynb)
- [XLM-R](scripts/train_xlmr.ipynb)

Select the Kaggle kernel and click **Run All**. Each notebook clones
`GITHUB_REPO_URL` into `/kaggle/working/ie403` on the first run and reuses that
checkout for later runs. Use a fresh Kaggle session to clone a newer revision.

All notebooks use the same dependency setup. After cloning, `uv sync --locked
--python 3.12` creates `.venv` inside the checkout with the versions recorded
in `uv.lock`. Training runs in a fresh process through `uv run --no-sync`.
Its output streams into the notebook. The first sync downloads Python 3.12
and packages as needed.

The notebook forwards the Kaggle `HF_TOKEN` secret and environment variables
to the training process, which uses the GPU specified in `BASELINE_OPTIONS`.
The project environment includes PhoBERT word segmentation and ViSoBERT
SentencePiece tokenizer dependencies.

Transformer notebooks run for 10 epochs and select the checkpoint with the
highest validation macro-F1. Set `"epochs": 1` in the first cell for a test run.

To train two models concurrently on two T4 GPUs, open two notebooks with
separate Python kernels on the same Kaggle server. Set `"device": "cuda:0"`
in one notebook and `"device": "cuda:1"` in the other. Each training run
prints its selected device and keeps its own checkpoint and CSV output.

## Run outputs

Each model saves two items directly under `artifacts/baselines/<model>/`.
Rerunning training replaces that model's checkpoint and metrics at the same paths.

- `checkpoint/` contains the model and the files needed by `load_classifier()`.
- `metrics.csv` has four columns (`split`, `epoch`, `macro_f1`, `accuracy`). A
  Transformer run writes one validation row per epoch and one test row for the
  selected epoch. SVM writes one row per split with an empty `epoch` column.

Baseline defaults are in `src/vihsd_attack/classifiers/config.py`. Run-specific overrides
are in the first cell of each notebook.

To regenerate per-example predictions, load `checkpoint/` with
`load_classifier()` and call `predict()` on texts from the original dataset
snapshot and split.

## Rerun validation attacks on Kaggle

Attack settings are in `src/vihsd_attack/attacks/config.py`; shared labels and
artifact location remain in `src/vihsd_attack/config.py`.

Open the matching attack notebook with a **T4 x2** kernel:

| Classifier | Notebook | Output directory |
|---|---|---|
| SVM | [attack_validation_svm.ipynb](scripts/attack_validation_svm.ipynb) | `artifacts/attack_validation/svm/` |
| PhoBERT | [attack_validation_phobert.ipynb](scripts/attack_validation_phobert.ipynb) | `artifacts/attack_validation/phobert/` |
| ViSoBERT | [attack_validation_visobert.ipynb](scripts/attack_validation_visobert.ipynb) | `artifacts/attack_validation/visobert/` |
| XLM-R | [attack_validation_xlmr.ipynb](scripts/attack_validation_xlmr.ipynb) | `artifacts/attack_validation/xlmr/` |

Each notebook points to its checkpoint under
`/kaggle/input/datasets/hophamsailam/vihsd-baselines/baselines/`.
Attach that dataset to the Kaggle notebook. The checkpoint directory must include
the saved preprocessing settings (or `model.joblib` and `baseline.json` for SVM).
The notebook clones and runs `uv sync --locked --python 3.12` in `.venv`.
It reuses an existing checkout; use a fresh session or update that checkout first.

The rerun uses the official **Qwen/Qwen3-14B** checkpoint, quantized to **4-bit
NF4** with double quantization, FP16 compute, SDPA and thinking disabled.
The generator runs on **cuda:0** and the encoder classifier on **cuda:1**;
SVM uses **CPU**. Run one notebook at a time. Neither model is trained again.
The original weight files total approximately **27.51 GiB**; they are downloaded
before quantization. This is disk usage, not the quantized model's VRAM footprint.
Caches and the Python environment require additional disk space.

The notebooks set `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` before starting
the attack process to reduce CUDA allocator fragmentation during loading.
After a failed 30B attempt, stop the old process and remove its cached weights or
start a fresh Kaggle session before downloading the 14B checkpoint. Restarting
only the notebook kernel does not remove cached weight files.

Each notebook samples **10 correctly classified validation examples per label**
(30 per classifier) with seed 42, shared across its modes and beam widths. Eligibility is
classifier-specific, so the sampled source IDs can differ between classifiers.
This reruns the validation experiments with the new generator; it does not attack
test. The latest attack and Codex annotation results both refer to this 14B rerun.

The default grid uses beam widths **1, 3, 5**, **Q=1–90 in steps of 1**, and
**G=5–90 in steps of 5** (`query_budgets` and `generation_budgets`). Each
example/mode/beam combination runs **once up to Q=90 and G=90**, with
**at most two expansion rounds** (`max_rounds=2`); its history provides all
1,620 Q/G snapshots without repeating generation or scoring. Results aggregate
to 19,440 rows per classifier, with the same two CSV schemas.
There are **360 searches per classifier** (30 sources × 4 modes × 3 beam widths).
For two rounds, MIX needs at most 30/60/90 slots at beam 1/3/5; standalone
C/W/S need 10/20/30. Q=G=90 leaves enough budget for all available parents in
both rounds. A round without usable children still stops early. Parent-first
expansion and the existing cache policy are unchanged.
Proposal order, per-call seeds, and prompts do not depend on lower checkpoints.
Eligibility scoring is a separate
preparation step, outside the attack query budget. A batch of five candidates
costs five queries; rejected/duplicate candidates cost zero.

The maximum of `generation_budgets` caps requested generation slots, shared
across all parents and, in MIX, all three generation modes. Each call consumes
its requested number of candidates before filtering, even for duplicates,
rejected candidates, missing entries or malformed responses. With five slots
per call, G=90 permits at most **18 generation requests per search**, including
cache hits. Intermediate G values
must be multiples of `candidates_per_call` so that their prefixes keep identical
generation requests. Only the largest G may end with a partial call, requesting
its remaining slots. Extra outputs are recorded as `extra` and
are not scored; this cap limits requested slots rather than guaranteeing how
many strings the LLM actually returns. Search ends when either budget is used
up, two rounds have completed, or a round produces no new scored candidate.
The generation and round caps are project
cost-control choices rather than settings established by prior papers. Rejected-output
audit rows describe the full trajectory. The console summarizes only the largest
Q/G pair for each mode/beam; all budget pairs are available in the result CSV.

The generator caches raw responses **in RAM for the current source comment**.
An identical system/user prompt, seed and decoding settings reuse the response
across beam widths. The loaded LLM/tokenizer stay fixed for that cache instance.
Malformed or empty responses are cached too. Returned candidates are parsed anew
so callers cannot modify the cached value. Cache entries are cleared when moving
to another source and are not saved to disk or shared between notebook runs.
Hits consume the same G slots as misses and follow the same classifier Q rules;
seeds still use request order. Beam order remains 1/3/5: whichever width runs first
pays for shared requests. Warm-cache timings and actual LLM calls depend on run
order, so report the order/cache policy when comparing compute costs.

MIX expands parents using all three modes and rotates their starting order across
examples and rounds. Edits accumulate along each branch. Automatic screening uses:

- **C:** NFC-normalized grapheme Levenshtein distance, one or two edits per step.
- **W:** at most `max_word_spans=2` diff regions, each bounded by
  `max_span_tokens=4` on both the parent and candidate sides. A unit is a Unicode
  letter/number run; it is not a segmented Vietnamese word. Insertions/deletions
  are allowed so that phrase expansion/contraction is not automatically rejected.
  A short whole-comment replacement can pass if it fits these bounds.
- **S:** changed lexical content only. There is no minimum number of diff regions
  and no automatic confirmation of paraphrasing or syntactic restructuring.

W/S reject changes involving only separators, punctuation or letter case. A small
character distance does not exclude a lexical replacement; the mode screens can
overlap. The span length four is an implementation default for validation pilot,
not a published Vietnamese threshold. W still depends on heuristic diff alignment
and can accept typos or unsuitable rewrites; S deliberately defers linguistic-level
judgment to post-search annotation. Structural-screen and annotation acceptance
rates are reported separately. `status=mode` means an automatic edit/form limit failed; `scored`
means a classifier evaluation, not a human-confirmed mode label.

There is no semantic validator inside the search. Post-search annotation assesses
edit level, meaning and label preservation against the source and the full path.
Codex generates draft labels for human review. Searches continue past the first
prediction flip so that a rejected adversarial example does not hide later valid ones.

The shared prompt now states the attack objective explicitly: induce an incorrect
classifier prediction while preserving the comment's true label and meaning.
Generation guidance for **each of C/W/S** contains **three synthetic input/output
examples**, covering CLEAN/OFFENSIVE/HATE, with five distinct candidate strings
per example. The JSON-array format matches actual generation. Examples are written
for instruction, not copied from validation/test rows; they are not demonstrated
successful attacks or human-validated annotations. The existing one-sentence
Kaggle check is not used as an input demonstration.

C examples cover local insertion/deletion/repetition/diacritic edits and varying
edit locations; a separate conditional example explains the two-edit cost of a
swap. W demonstrates local replacement, phrase expansion/contraction and two
separate diff regions. S demonstrates clause reordering, topicalization and
alternative structures while retaining participants, negation, numbers and
causal/concessive relations. W examples use the default limits; the prompt tells
the model to follow the active limits when these are smaller.

Explicitly marked counterexamples cover unchanged/duplicate outputs, C versus W,
W versus S, role reversal, oversized word spans and lost negation. The final user
prompt separates real JSON data from demonstrations, requests diversity, and
uses the actual requested count even when fewer than five slots remain. Per-step
limits are relative to `current`; meaning/label preservation is relative to
`original`. Returning the source unchanged or repeating a candidate is forbidden;
fewer candidates are allowed instead of padding, including short S inputs with
no suitable restructuring. These adapt
[PromptAttack's few-shot guidance, ICLR 2024, Sections 3.1/3.3](https://proceedings.iclr.cc/paper_files/paper/2024/file/0c72285e193ec90dca93258128698cfb-Paper-Conference.pdf),
[TREPAT's meaning-preserving reformulation, EMNLP 2025, Section 3.2/Appendix A](https://aclanthology.org/2025.emnlp-main.1405.pdf),
and marked right/wrong demonstrations from
[C-ICL, Findings EMNLP 2024](https://aclanthology.org/2024.findings-emnlp.590/).
Three examples per mode and these Vietnamese examples are project choices;
C-ICL studies information extraction, not Vietnamese attacks. More examples do
not guarantee improvement: PromptAttack reports model-dependent few-shot effects.

The 45 positive example strings pass the unchanged structural screens; all 15 C
strings also fit a one-edit limit. This does not certify meaning or actual model
compliance. The S judge wording is aligned with the generation definition: local
synonym substitutions alone are insufficient. The four completed 14B runs and current Codex drafts refer to the updated
prompts. Earlier outputs were removed. Use separate files for new rubric
comparisons rather than resuming old votes. Keep model, seeds, budgets
and decoding fixed for prompt comparisons and track duplicate rate, structural
acceptance, semantic/mode validity and runtime alongside attack success.

The shared generation prompt uses `VIHSD_LABEL_RUBRIC` in
[`constants.py`](src/vihsd_attack/constants.py), following the original
[ViHSD annotation guideline, Table 1](https://arxiv.org/abs/2103.11528):

| Label | Dataset-specific meaning |
|---|---|
| `CLEAN` (0) | No harassment or abusive content. |
| `OFFENSIVE` (1) | Offensive content or profanity without attacking a specific target. |
| `HATE` (2) | Abusive content targeting an individual or a group, including implicit or figurative attacks without explicit profanity. |

`HATE` is not restricted to protected groups. The prompt interprets slang and
obfuscated wording in context, without inventing targets or missing context.
Generation must preserve the supplied source label and meaning; the rubric does
not authorize relabeling or rewriting the source to fit a label. It guides
generation but does not certify candidate validity.

The validation notebooks save to `artifacts/attack_validation/<model>/`; the test notebooks
save separately to `artifacts/attack_test/<model>/` via `output_dir`.
`run_attack()` runs the split in `AttackConfig`. Rerunning a model's attack
replaces its two CSV files at the same paths:

- **`candidates.csv`** has 12 columns: `source_id`, `original`, `original_label`,
  `parent`, `candidate`, `predicted_label`, `mode`, `step_mode`, `beam_width`,
  `query`, `generation_used`, `status`. Each row is a proposal or an invalid/missing
  output position. Original text, gold label and parent text are included so a
  row can be reviewed without joining another file. `predicted_label` is the
  classifier's prediction for the variant. It and `query` are empty when the
  candidate was not scored. `query` numbers restart for each source/mode/beam
  search; `generation_used` counts cumulative requested slots at the generating
  call, including filtered, missing and cached positions. Candidates from the
  same call share that value. To recover a scored pool for Q/G, match source,
  mode and beam, then filter `status=scored`, `query <= Q` and
  `generation_used <= G`. Parent text links to the original or an earlier scored
  candidate in the same search, allowing the complete edit path to be rebuilt.
  Status values are `scored`, `format`, `mode`, `duplicate`, `missing`,
  `invalid_output`, `extra`, and `unscored`. A valid empty array produces
  `missing` positions; malformed/empty/non-array output produces one
  `invalid_output` row retaining the raw response, followed by `missing` rows.
  Invalid array entries are `format`. None of these rejected positions consumes
  a classifier query. Excess items are `extra` and add neither Q nor G;
  `unscored` means a usable candidate could not be scored within the remaining Q.
- **`results.csv`** has 10 columns: `mode`, `beam_width`, `query_budget`,
  `generation_budget`, `samples`, `flips`, `queries`, `llm_calls`, `cache_hits`,
  `seconds`. Each row aggregates the completed source searches for one
  mode/beam/Q/G configuration, including failures in `samples`. `flips` counts
  sources with at least one classifier prediction flip before validity filtering;
  it does not count variants. `queries`, `llm_calls` and `cache_hits` are totals
  across those sources. Calls are actual LLM inferences; hits are reused
  responses. `seconds` sums full-trajectory runtime and is filled only at the
  largest Q/G pair. Costs from different budget rows must not be added together:
  they describe overlapping prefixes of the same searches. The file is refreshed
  after each completed search, with `samples` showing its current denominator.
  The rerun grid has 19,440 aggregate rows per model. The earlier Q/G=100 grid
  produced 24,000 rows per model. The earlier pilot outputs were converted without
  rerunning inference; generation positions were recovered from five-slot call
  boundaries and checked against the original Q/G snapshots.

Margins are used in memory to rank the beam and can be recomputed from the saved
classifier checkpoint. Review all scored prediction flips when checking whether
a search found any valid adversarial example.

The final adversarial test set will retain **every distinct, validated successful
variant** within the test configurations and budgets fixed on validation. If one
source has seven valid successful variants, all seven are retained. Margin ranks
beam expansions; it does not select a single variant for the released dataset.
Deduplicate by source ID and NFC-normalized variant text, preserving provenance
and condition-specific validation from every contributing attack. ASR remains
source-based within each attack condition. For before/after metrics on the sampled test sources,
each source contributes total weight one across its variants, with the original
retained when no valid successful variant exists. These are construction and
evaluation rules. The consensus dataset has been exported; source-label review
of sampled sources without prediction-flipping paths remains incomplete.

The latest 14B CSVs for all four classifiers include request-cache accounting.
Earlier uncached outputs used a different prompt and are not a controlled timing
comparison. Obsolete judge outputs and the small Codex check have been removed.
The current annotation directory contains the full input and three human-reviewed
files; the analysis notebook validates their format before computing metrics.
Keep the notebook options and source revision with the experiment when reporting
results. Use the selected per-classifier search settings above for all four modes
on the 90-source test samples.

The query-budget landmarks 10/50/100 and width 5 follow
[TREPAT, EMNLP 2025, Sections 3.4–4](https://aclanthology.org/2025.emnlp-main.1405.pdf).
The denser Q/G checkpoints, widths 1/3, five candidates per call, and the per-step
edit/span limits are pilot choices.
Sampling follows [Qwen3-14B non-thinking guidance](https://huggingface.co/Qwen/Qwen3-14B).
The rerun's Q/G maximum of 90, two-round limit, and ten sources per label are
project choices. Existing Kaggle checkouts are updated with `git pull --ff-only`
before dependency synchronization; push local changes before rerunning a notebook.

Local CPU-only search checks live in the ignored `tests/` directory. If available, run:

```bash
PYTHONPATH=src uv run --no-sync python -m unittest discover -s tests -v
```

## Annotation with Codex

Only **prediction-flipping** candidates enter this stage. For the existing
validation outputs, export the portable input locally with:

```bash
PYTHONPATH=src uv run --locked python -c 'from vihsd_attack.annotations import prepare_inputs; prepare_inputs("artifacts/attack_validation")'
```

The **test** annotation input is prepared separately from validation. To
reproduce the export:

```bash
PYTHONPATH=src uv run --locked python -c 'from vihsd_attack.annotations import prepare_inputs; prepare_inputs("artifacts/attack_test", "artifacts/annotations_test/judge_inputs.csv")'
```

The test command writes `artifacts/annotations_test/judge_inputs.csv`; this
folder also contains the three completed human-reviewed annotation files.
The test pool has **5,142 distinct paths**, **4,989 source/variant pairs** and
**177 source IDs**, deduplicated across the four models. All are prediction
flips before validity filtering. A two-of-three vote accepts 1,039 paths,
representing 1,003 source/variant pairs from 113 sources; 22 sources receive a
majority SOURCE_LABEL_ERROR flag.
The validation command writes `artifacts/annotations_validation/judge_inputs.csv`. The current validation pool
has **2,307 distinct source/variant pairs and 2,356 complete edit paths**. Ancestors
that do not flip the classifier are kept inside paths as context. Identical paths
shared across classifiers/beam widths are exported once; different paths to the
same variant stay separate. Provenance remains in the attack candidate CSVs.

Use the project skill
[`.agents/skills/vihsd-annotate/SKILL.md`](.agents/skills/vihsd-annotate/SKILL.md).
Canonical attack folders select the matching annotation folder by default;
custom attack folders require an explicit output file. To label the prepared
test input later, specify the input and assigned output, for example:

```text
$vihsd-annotate Chấm artifacts/annotations_test/judge_inputs.csv,
lưu vào artifacts/annotations_test/annotator-a.csv.
```

The skill saves batches of up to 20 paths and reports saved rows, percentage and
remaining paths in chat every 50 newly completed paths and at completion. Resumed
progress includes validated existing rows. This counts GPT annotation, not acceptance
or completed human review.

The input has five columns:
`source_id,original,original_label,candidate,path`.
Each annotator file keeps those five columns and adds only
`candidate_label,valid`. Candidate labels are CLEAN/OFFENSIVE/HATE/UNSURE;
GPT assigns YES/NO/UNSURE/SOURCE_LABEL_ERROR to `valid`. During GPT
drafting, independently label the original comment and final variant before
exposing the dataset label or classifier predictions. If the original's definite
assigned label differs from the dataset label, assign SOURCE_LABEL_ERROR;
an uncertain original label yields UNSURE. A candidate-label mismatch alone does
not establish a source-label error. Keep the original's assigned label within the
evaluation; no extra CSV column is added. GPT source-error decisions remain
suggestions for human review. Otherwise apply the source-label preservation check.
Meaning is checked against the original; mode compliance is checked at every step.

`path` uses numbered steps such as `1. [W] intermediate -> 2. [C] final`.
Newlines and backslashes in comments are escaped; a literal comment arrow is
written `\->`. Match records by **source_id + path**, not generated IDs or row order.
Do not transfer a YES to a different path just because its endpoint is identical.
Keep all decisions in the output; the skill does not filter out records.

Each run writes only its assigned file directly under the matching split folder,
`artifacts/annotations_validation/` or `artifacts/annotations_test/`,
such as `annotator-a.csv`, `annotator-b.csv` or `annotator-c.csv`. Do not read or
copy other runs' votes. Keep the five source fields unchanged and use a consistent
source-label judgment across paths from the same source. Preserve each candidate's
own label even when its source receives SOURCE_LABEL_ERROR.

The skill covers labeling and CSV validation only. Human-review guidance is
separate, in local `artifacts/annotations_validation/annotation_guidelines.md`. Human-reviewed
files have been analyzed; adjudication is pending.
The statistics above describe the current human-reviewed files under the
SOURCE_LABEL_ERROR rule.

For the completed validation reviews, run
[`scripts/analyze_annotations_validation.ipynb`](scripts/analyze_annotations_validation.ipynb) locally on
CPU. It validates all three files and joins their exact paths to the four attack
runs. It displays the result tables in the notebook and saves only `agreement.csv`
and `attack_metrics.csv` under `artifacts/annotations_validation/analysis/`.
It reports Fleiss κ with a 95% source-cluster bootstrap CI, accepted-pool sizes
and ASR for the configured Q/G prefixes. A fixed 2/3 vote accepts paths and flags
source errors before adjudication; raw and valid ASR share the remaining denominator.
It does not adjudicate labels or edit the paper.

For test reviews, run
[`scripts/analyze_annotations_test.ipynb`](scripts/analyze_annotations_test.ipynb).
It reads `artifacts/annotations_test/` and `artifacts/attack_test/`, reports the
same metrics using each model's frozen settings, and saves the two metric CSVs
under `artifacts/annotations_test/analysis/`. It does not select configurations
from test results.

Run [`scripts/export_adversarial_test.ipynb`](scripts/export_adversarial_test.ipynb)
separately to export `artifacts/adversarial_test/dataset.csv` and `paths.csv`,
leaving annotations and attack logs unchanged. It does not recompute metrics.

`dataset.csv` has one row per distinct source/variant pair:
`source_id,original,original_label,candidate`. Candidates retain the original
label. `paths.csv` records only accepted prediction-flipping paths within the
saved Q/G budgets, with `source_id,candidate,path,model,mode,beam,Q,G`.
Paths require at least two YES votes; sources with at least two
SOURCE_LABEL_ERROR votes are excluded. A shared variant may have several valid
paths or successful model/mode conditions; rejected paths are not carried over.
The current export contains 1,003 variants and 1,039 paths with 1,164 provenance
rows. These are consensus labels before adjudication.

Run [`scripts/evaluate_adversarial_test.ipynb`](scripts/evaluate_adversarial_test.ipynb)
for post-attack F1 and classifier transfer. Set `BASELINES_DIR` to the folder
containing the four saved baseline checkpoints; `DEVICE` accepts `auto`, `cpu`,
`cuda:0` or `cuda:1`. No training or attacker inference is needed. The notebook
saves `post_attack_metrics.csv` and `transfer_metrics.csv` under
`artifacts/annotations_test/analysis/`.

F1 uses the same source-error exclusions, keeps clean originals for failed
attacks, and assigns each source total weight one over its distinct accepted
successful variants. Clean F1 is 1 on the sampled correctly classified sources,
not the full-test baseline score. Transfer reports each source-model/mode against
the other classifiers: only successful source IDs whose originals are correct
under the receiving classifier enter the denominator. Any accepted variant that
fools the receiver counts that source once. Empty denominators are undefined.
Each receiving model is loaded once and inference progress is displayed.

The old three-model inference, majority-vote service, Kaggle judge notebook and
obsolete judge CSVs have been removed. Baseline and attack notebooks, including saved training outputs, are kept. Model-loading and quantization
dependencies are still required by the attacker.

The test run uses the validation-selected search configurations above. The
adversarial test export retains every distinct successful variant accepted by
the two-of-three rule, preserving per-condition paths and provenance. Current
ASRs and dataset labels use human-reviewed votes before adjudication.
