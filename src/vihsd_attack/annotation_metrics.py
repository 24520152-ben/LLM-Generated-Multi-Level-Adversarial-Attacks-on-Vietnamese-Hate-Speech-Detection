"""Paper metrics for three human-reviewed annotation files."""

import csv
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from vihsd_attack.annotations import INPUT_FIELDS, format_path, input_key, load_inputs
from vihsd_attack.config import LABELS

REVIEWERS = ("A", "B", "C")
VALID_VALUES = ("YES", "NO", "UNSURE", "SOURCE_LABEL_ERROR")
DEFAULT_BUDGETS = ((25, 25), (55, 80), (90, 90))


def _read_csv(path: Path) -> list[dict]:
    """Read UTF-8 records, including an optional BOM."""
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def _load_reviews(directory: Path) -> tuple[list[dict], dict, dict]:
    """Align complete reviews by source/path and reject inconsistent decisions."""
    inputs = load_inputs(directory / "judge_inputs.csv")
    expected = {input_key(row): row for row in inputs}
    reviews, errors = {}, {}
    for reviewer in REVIEWERS:
        path = directory / f"annotator-{reviewer.lower()}.csv"
        rows = _read_csv(path)
        if not rows or list(rows[0]) != [*INPUT_FIELDS, "candidate_label", "valid"]:
            raise ValueError(f"Expected seven annotation columns: {path}")
        keyed = {input_key(row): row for row in rows}
        if len(keyed) != len(rows) or set(keyed) != set(expected):
            raise ValueError(f"Missing, extra or duplicated source/path keys: {path}")
        sources, endpoints = defaultdict(set), defaultdict(set)
        for key, row in keyed.items():
            if (
                None in row
                or any(
                    not isinstance(value, str) or not value.strip()
                    for value in row.values()
                )
                or any(row[field] != expected[key][field] for field in INPUT_FIELDS)
                or row["candidate_label"] not in (*LABELS, "UNSURE")
                or row["valid"] not in VALID_VALUES
                or (
                    row["valid"] == "YES"
                    and row["candidate_label"] != row["original_label"]
                )
            ):
                raise ValueError(f"Invalid annotation or modified input: {path}, {key}")
            sources[row["source_id"]].add(row["valid"])
            endpoints[row["source_id"], row["candidate"]].add(row["candidate_label"])
        if any(
            "SOURCE_LABEL_ERROR" in values and len(values) > 1
            for values in sources.values()
        ):
            raise ValueError(f"Partial SOURCE_LABEL_ERROR decisions: {path}")
        if any(len(values) > 1 for values in endpoints.values()):
            raise ValueError(f"Different labels for the same source/candidate: {path}")
        reviews[reviewer] = keyed
        errors[reviewer] = {
            source
            for source, values in sources.items()
            if "SOURCE_LABEL_ERROR" in values
        }
    return inputs, reviews, errors


def _agreement(votes, sources, bootstrap, seed):
    """Compute three-rater Fleiss kappa with a source-cluster bootstrap CI."""
    votes = np.asarray(votes, dtype=int)
    if (
        votes.ndim != 2
        or votes.shape[1] != 3
        or len(votes) != len(sources)
        or not len(votes)
    ):
        raise ValueError("Agreement requires three complete votes per item")
    if bootstrap < 1:
        raise ValueError("bootstrap must be positive")
    groups, index = np.unique(sources, return_inverse=True)
    counts = np.eye(int(votes.max()) + 1)[votes].sum(axis=1)
    agreement = (np.square(counts).sum(axis=1) - 3) / 6
    statistics = np.column_stack((np.ones(len(votes)), agreement, counts))
    clusters = np.zeros((len(groups), statistics.shape[1]))
    np.add.at(clusters, index, statistics)
    draws = np.random.default_rng(seed).multinomial(
        len(groups), np.full(len(groups), 1 / len(groups)), size=bootstrap
    )
    totals = np.vstack((statistics.sum(axis=0), draws @ clusters))
    n = totals[:, 0]
    chance = np.square(totals[:, 2:] / (3 * n[:, None])).sum(axis=1)
    kappa = np.divide(
        totals[:, 1] / n - chance,
        1 - chance,
        out=np.full_like(chance, np.nan),
        where=1 - chance > 1e-12,
    )
    defined = kappa[1:][np.isfinite(kappa[1:])]
    low, high = (
        np.quantile(defined, (0.025, 0.975)) if len(defined) else (np.nan, np.nan)
    )
    return {
        name: float(value) if np.isfinite(value) else None
        for name, value in zip(("kappa", "ci_low", "ci_high"), (kappa[0], low, high))
    }


def _agreement_tables(inputs, reviews, bootstrap, seed):
    """Measure agreement separately for candidate labels and validity."""
    rows = []
    for field, categories in (
        ("candidate_label", (*LABELS, "UNSURE")),
        ("valid", VALID_VALUES),
    ):
        votes = [
            [
                categories.index(reviews[name][input_key(row)][field])
                for name in REVIEWERS
            ]
            for row in inputs
        ]
        scores = _agreement(
            votes, [row["source_id"] for row in inputs], bootstrap, seed
        )
        rows.append({"decision": field, **scores})
    return rows


def _selections(reviews, errors):
    """Use a fixed two-of-three rule for YES and source-error decisions."""
    yes = Counter(
        key
        for records in reviews.values()
        for key, row in records.items()
        if row["valid"] == "YES"
    )
    bad = Counter(source for sources in errors.values() for source in sources)
    return {key for key, count in yes.items() if count >= 2}, {
        source for source, count in bad.items() if count >= 2
    }


def _attack_tables(directory, inputs, accepted, flagged, budgets, export_rows=None):
    """Match exact edit paths to the saved classifier/budget conditions."""
    expected = {input_key(row): row for row in inputs}
    seen, sampled, output = set(), set(), []
    files = sorted(directory.glob("*/candidates.csv"))
    if not files:
        raise ValueError(f"No attack candidates under {directory}")
    for path in files:
        histories, sources, flips = {}, defaultdict(set), defaultdict(list)
        for row in _read_csv(path):
            condition = row["mode"], int(row["beam_width"])
            source = row["source_id"]
            sources[condition].add(source)
            if row["status"] != "scored":
                continue
            history = histories.setdefault((source, *condition), {row["original"]: []})
            if (
                int(row["query"]) != len(history)
                or row["parent"] not in history
                or row["candidate"] in history
            ):
                raise ValueError(
                    f"Broken attack ancestry: {path}, {source}, {condition}"
                )
            if row["predicted_label"] not in LABELS or row["step_mode"] not in {
                "C",
                "W",
                "S",
            }:
                raise ValueError(f"Invalid attack prediction/mode: {path}, {source}")
            steps = [
                *history[row["parent"]],
                {
                    "mode": row["step_mode"],
                    "text": unicodedata.normalize("NFC", row["candidate"]),
                },
            ]
            history[row["candidate"]] = steps
            if row["predicted_label"] == row["original_label"]:
                continue
            key = source, format_path(steps)
            if key not in expected or any(
                unicodedata.normalize("NFC", row[field]) != expected[key][field]
                for field in ("original", "original_label", "candidate")
            ):
                raise ValueError(f"Attack/annotation mismatch: {path}, {key}")
            seen.add(key)
            flips[condition].append(
                (key, int(row["query"]), int(row["generation_used"]))
            )
        if not sources:
            raise ValueError(f"Empty attack file: {path}")
        sampled.update(set.union(*sources.values()))
        results = _read_csv(path.with_name("results.csv"))
        available = {
            (int(row["query_budget"]), int(row["generation_budget"])) for row in results
        }
        if budgets is not None and set(budgets) - available:
            raise ValueError(
                f"Missing Q/G budgets in {path.parent}: {set(budgets) - available}"
            )
        for row in results:
            q, g = int(row["query_budget"]), int(row["generation_budget"])
            if budgets is not None and (q, g) not in budgets:
                continue
            condition = row["mode"], int(row["beam_width"])
            group = sources[condition]
            keys = {
                key
                for key, query, generation in flips[condition]
                if query <= q and generation <= g
            }
            raw = {key[0] for key in keys}
            if len(group) != int(row["samples"]) or len(raw) != int(row["flips"]):
                raise ValueError(
                    f"Attack counts disagree: {path}, {condition}, {q}/{g}"
                )
            excluded = group & flagged
            remaining = len(group) - len(excluded)
            valid = {key[0] for key in keys & accepted} - excluded
            raw_count = len(raw - excluded)
            if export_rows is not None:
                export_rows.extend(
                    {
                        "source_id": key[0],
                        "candidate": expected[key]["candidate"],
                        "path": key[1],
                        "model": path.parent.name,
                        "mode": condition[0],
                        "beam": condition[1],
                        "Q": q,
                        "G": g,
                    }
                    for key in sorted(keys & accepted)
                    if key[0] not in flagged
                )
            output.append(
                {
                    "model": path.parent.name,
                    "mode": condition[0],
                    "beam": condition[1],
                    "Q": q,
                    "G": g,
                    "samples": remaining,
                    "excluded_sources": len(excluded),
                    "raw_flips": raw_count,
                    "valid_flips": len(valid),
                    "raw_ASR": raw_count / remaining if remaining else None,
                    "valid_ASR": len(valid) / remaining if remaining else None,
                }
            )
    if seen != set(expected):
        raise ValueError("Attack files do not reproduce the full annotation pool")
    return output, sampled


def select_attack_configs(rows):
    """Maximize mean valid-ASR across modes; break ties by G, Q, then beam."""
    groups, model_modes, model_sizes = (
        defaultdict(list),
        defaultdict(set),
        defaultdict(set),
    )
    for row in rows:
        model = row["model"]
        groups[model, row["beam"], row["Q"], row["G"]].append(row)
        model_modes[model].add(row["mode"])
        model_sizes[model].add(row["samples"])
    choices = defaultdict(list)
    for (model, beam, q, g), modes in groups.items():
        if len(model_sizes[model]) != 1 or min(model_sizes[model]) <= 0:
            raise ValueError(f"Selection needs a fixed positive denominator: {model}")
        if (
            len(modes) != len(model_modes[model])
            or {r["mode"] for r in modes} != model_modes[model]
        ):
            raise ValueError(
                f"Selection needs every mode for each configuration: {model}"
            )
        # Fixed mode count and denominator make integer totals equivalent to mean ASR.
        score = sum(row["valid_flips"] for row in modes)
        choices[model].append((score, g, q, beam))
    selected = []
    for model, options in sorted(choices.items()):
        score, g, q, beam = min(options, key=lambda x: (-x[0], *x[1:]))
        n = next(iter(model_sizes[model]))
        selected.append(
            {
                "model": model,
                "beam": beam,
                "Q": q,
                "G": g,
                "mean_valid_ASR": score / (len(model_modes[model]) * n),
            }
        )
    return selected


def _write_csv(path, rows, fields=None):
    """Save a CSV, including a header for an empty export."""
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields if fields is not None else list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export_adversarial_test(annotation_dir, attack_dir, output_dir):
    """Export distinct accepted variants and their successful attack conditions.

    Use two-of-three YES votes for each exact path, excluding majority-flagged
    source-label errors. Provenance includes only prediction flips within each
    saved condition's Q/G budget. Original annotations and attack logs are unchanged.
    """
    inputs, reviews, errors = _load_reviews(Path(annotation_dir))
    accepted, flagged = _selections(reviews, errors)
    provenance = []
    _attack_tables(Path(attack_dir), inputs, accepted, flagged, None, provenance)
    fields = ["source_id", "original", "original_label", "candidate"]
    sources = {row["source_id"]: row for row in inputs}
    pairs = sorted({(row["source_id"], row["candidate"]) for row in provenance})
    dataset = [
        {
            "source_id": source,
            "original": sources[source]["original"],
            "original_label": sources[source]["original_label"],
            "candidate": candidate,
        }
        for source, candidate in pairs
    ]
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "dataset.csv", dataset, fields)
    _write_csv(
        output / "paths.csv",
        provenance,
        ["source_id", "candidate", "path", "model", "mode", "beam", "Q", "G"],
    )
    counts = {
        "variants": len(dataset),
        "paths": len({(row["source_id"], row["path"]) for row in provenance}),
        "sources": len({source for source, _ in pairs}),
        "provenance_rows": len(provenance),
    }
    print(f"Exported {counts}: {output}", file=sys.stderr, flush=True)
    return counts


def analyze_annotations(
    annotation_dir,
    attack_dir,
    output_dir,
    bootstrap=2000,
    seed=42,
    budgets=DEFAULT_BUDGETS,
    select_configs=True,
):
    """Return agreement, accepted-pool sizes and ASR; save two numeric CSVs.

    Args:
        annotation_dir: Input and three human annotation CSVs.
        attack_dir: Model folders with candidates.csv and results.csv.
        output_dir: Destination for the two metric CSVs.
        bootstrap: Source-cluster resamples for 95% kappa CIs.
        seed: Bootstrap random seed.
        budgets: Saved Q/G prefixes to compare, or None to report all saved settings.
        select_configs: Select settings on validation; set False for held-out test.

    Returns:
        Paper tables, selected attack settings and counts; source files are unchanged.
    """
    if budgets is not None:
        budgets = tuple(map(tuple, budgets))
        if not budgets:
            raise ValueError("At least one Q/G budget is required")
    inputs, reviews, errors = _load_reviews(Path(annotation_dir))
    print("Computing agreement and ASR...", file=sys.stderr, flush=True)
    agreement = _agreement_tables(inputs, reviews, bootstrap, seed)
    accepted, flagged = _selections(reviews, errors)
    all_attacks, sampled = _attack_tables(
        Path(attack_dir), inputs, accepted, flagged, None
    )
    for model in {row["model"] for row in all_attacks}:
        available = {
            (row["Q"], row["G"]) for row in all_attacks if row["model"] == model
        }
        if budgets is not None and set(budgets) - available:
            raise ValueError(
                f"Missing Q/G budgets for {model}: {set(budgets) - available}"
            )
    selection = select_attack_configs(all_attacks) if select_configs else []
    attacks = [
        row for row in all_attacks if budgets is None or (row["Q"], row["G"]) in budgets
    ]
    indexed = {input_key(row): row for row in inputs}
    pool = [
        {
            "paths": len(accepted),
            "pairs": len({(key[0], indexed[key]["candidate"]) for key in accepted}),
            "sources": len({key[0] for key in accepted}),
            "excluded_sources": len(flagged),
        }
    ]
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "agreement.csv", agreement)
    _write_csv(output / "attack_metrics.csv", attacks)
    return {
        "agreement": agreement,
        "pool": pool,
        "attacks": attacks,
        "selection": selection,
        "counts": {
            "paths": len(inputs),
            "pairs": len({(row["source_id"], row["candidate"]) for row in inputs}),
            "annotated_sources": len({row["source_id"] for row in inputs}),
            "sampled_sources": len(sampled),
        },
    }
