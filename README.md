# ViHSD Baselines and Adversarial Attacks

This project evaluates Vietnamese hate speech classifiers on ViHSD. Qwen3-14B
(4-bit NF4) proposes edits, and beam search explores up to two rounds at the
character (C), word or phrase (W), and sentence (S) levels. MIX combines all
three. Three people review GPT suggestions for the meaning, label, and edit
level of each prediction-flipping path.

[Research proposal and detailed results](project_proposal.md) ·
[Vietnamese paper (local PDF)](artifacts/paper/main.pdf)

## Main results

On the sampled test set, **1,003 distinct source–variant pairs from 113 sources**
passed the two-of-three review rule across **5,142 reviewed edit paths**.
Character edits had the highest valid attack success rate (ASR) among the
single-level modes for all four classifiers. MIX had the highest valid ASR on
each classifier's sample.

| Model | Clean test macro-F1 | Test beam / Q / G | Valid test ASR (MIX) |
|---|---:|---:|---:|
| Linear SVM | 61.83% | 5 / 43 / 80 | 33.33% |
| PhoBERT-base | 64.10% | 3 / 38 / 60 | 37.80% |
| ViSoBERT | 66.67% | 5 / 52 / 90 | 31.33% |
| XLM-R-base | 64.90% | 3 / 29 / 50 | 25.61% |

**Q** caps classifier evaluations. **G** caps requested generation slots before
filtering. The test settings are selected on validation and frozen for test.
Each classifier uses 30 correctly classified validation sources and 90 correctly
classified test sources, balanced by label with seed 42. Clean F1 above uses
the full test split. Valid ASR counts successes per source within each
classifier's own sample.

## Run on Kaggle

1. Enable Internet access, accept the access conditions for
   [ViHSD](https://huggingface.co/datasets/uitnlp/vihsd), and add a Hugging Face
   read token as the Kaggle secret `HF_TOKEN`.
2. Open the notebook for the desired stage and choose **Run All**. The notebooks
   install the locked dependencies with `uv` and Python 3.12. Use a GPU for
   encoder training and **T4 x2** for attack runs.
3. Before running an attack, attach the baseline checkpoints and check
   `ATTACK_OPTIONS["checkpoint_dir"]`. Attack notebooks reuse saved checkpoints.

| Model | Train baseline | Validation attack | Test attack |
|---|---|---|---|
| SVM | [Train](scripts/train_svm.ipynb) | [Validation](scripts/attack_validation_svm.ipynb) | [Test](scripts/attack_test_svm.ipynb) |
| PhoBERT | [Train](scripts/train_phobert.ipynb) | [Validation](scripts/attack_validation_phobert.ipynb) | [Test](scripts/attack_test_phobert.ipynb) |
| ViSoBERT | [Train](scripts/train_visobert.ipynb) | [Validation](scripts/attack_validation_visobert.ipynb) | [Test](scripts/attack_test_visobert.ipynb) |
| XLM-R | [Train](scripts/train_xlmr.ipynb) | [Validation](scripts/attack_validation_xlmr.ipynb) | [Test](scripts/attack_test_xlmr.ipynb) |

Download Kaggle outputs into the matching local paths, keeping the per-model
folders. Baselines save `checkpoint/` and `metrics.csv` under
`artifacts/baselines/<model>/`. Attacks save `candidates.csv` and `results.csv`
under `artifacts/attack_validation/<model>/` or `artifacts/attack_test/<model>/`.

## Review and analyze locally

Export the paths for the split you want to review. This test example writes
`artifacts/annotations_test/judge_inputs.csv`. Use `attack_validation` to export
the validation paths to their own folder.

```bash
PYTHONPATH=src uv run --locked python -c 'from vihsd_attack.annotations import prepare_inputs; prepare_inputs("artifacts/attack_test")'
```

Use the [Codex annotation skill](.agents/skills/vihsd-annotate/SKILL.md) to draft
three separate CSVs, then have each reviewer edit their assigned CSV. The
analysis uses votes on the same complete path, accepting at least two **YES**
votes and excluding sources flagged by at least two **SOURCE_LABEL_ERROR**
votes. The resulting labels are consensus decisions before adjudication.

| Notebook | Output |
|---|---|
| [Analyze validation reviews](scripts/analyze_annotations_validation.ipynb) | Agreement and ASR for selecting test settings |
| [Analyze test reviews](scripts/analyze_annotations_test.ipynb) | Agreement and ASR at the frozen settings |
| [Export adversarial test set](scripts/export_adversarial_test.ipynb) | Unique pairs in `dataset.csv` and their provenance in `paths.csv` under `artifacts/adversarial_test/` |
| [Evaluate the adversarial test set](scripts/evaluate_adversarial_test.ipynb) | Source-weighted macro-F1 and cross-classifier transfer using saved checkpoints |

Review and metric CSVs live under `artifacts/annotations_validation/` and
`artifacts/annotations_test/`. Git ignores `artifacts/`, including the paper and
experiment outputs.
