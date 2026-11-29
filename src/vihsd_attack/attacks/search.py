"""Budget-independent beam trajectories with per-query pilot records."""

import hashlib
import math
from dataclasses import dataclass
from itertools import product
from time import perf_counter

from vihsd_attack.attacks.config import AttackConfig
from vihsd_attack.attacks.filters import mode_matches
from vihsd_attack.config import LABELS
from vihsd_attack.data import Example


@dataclass
class Candidate:
    """One beam state and its score relative to the source label."""

    text: str
    margin: float


def margin(scores: list[float], label: int) -> float:
    """Return the highest competing class score minus the source class score."""
    if len(scores) != len(LABELS) or not all(math.isfinite(x) for x in scores):
        raise ValueError("Classifier must return three finite scores")
    return max(score for i, score in enumerate(scores) if i != label) - scores[label]


def beam_search(
    example: Example,
    initial_scores: list[float],
    classifier,
    generator,
    config: AttackConfig,
    mode: str,
    beam_width: int,
) -> tuple[list[dict], list[dict]]:
    """Search up to max_rounds and read Q/G results from the same trajectory.

    Args:
        example: Correctly classified source example.
        initial_scores: Eligibility scores, obtained outside the attack budget.
        classifier: Loaded baseline with predict_scores().
        generator: Candidate generator with generate().
        config: Budgets, structural screens, and sampling settings.
        mode: C, W, S, or MIX for this search.
        beam_width: Number of states retained after each round.

    Returns:
        Candidate audit rows and per-budget result rows. Success is automatic;
        semantic and label validity must be assessed separately by annotators.
    """
    if mode not in {"C", "W", "S", "MIX"} or beam_width < 1:
        raise ValueError("Invalid mode or beam width")
    if max(range(len(initial_scores)), key=initial_scores.__getitem__) != example.label:
        raise ValueError("Only correctly classified examples can be attacked")
    original = Candidate(example.text, margin(initial_scores, example.label))
    beam, seen = [original], {example.text}
    events, scored, calls_at_query = [], [], []
    queries_at_call = []
    hits_at_call = [0]
    queries = calls = round_id = slots_used = 0
    seed_key = f"{config.seed}:{example.id}:{mode}".encode()
    seed = int.from_bytes(hashlib.sha256(seed_key).digest()[:4], "big")
    max_queries = max(config.query_budgets)
    max_slots = max(config.generation_budgets)
    started = perf_counter()
    while (
        beam
        and round_id < config.max_rounds
        and queries < max_queries
        and slots_used < max_slots
    ):
        children = []
        # Rotate MIX's starting mode across examples and rounds, independent of Q.
        modes = [mode] if mode != "MIX" else ["C", "W", "S"]
        offset = (seed + round_id) % len(modes)
        modes = modes[offset:] + modes[:offset]
        for parent, step_mode in product(beam, modes):
            count = min(config.candidates_per_call, max_slots - slots_used)
            if queries >= max_queries or count == 0:
                break
            calls += 1
            # Reserve requested slots even when generation fails or is filtered.
            slots_used += count
            generated = generator.generate(
                example.text,
                parent.text,
                example.label,
                step_mode,
                (seed + calls) % (2**32),
                count,
            )
            hits_at_call.append(hits_at_call[-1] + int(generated.cache_hit))
            pending = []
            proposals = generated.candidates
            slots = proposals + [None] * max(0, count - len(proposals))
            for slot, value in enumerate(slots):
                text = value.strip() if isinstance(value, str) else ""
                row = {
                    "step_mode": step_mode,
                    "parent": parent.text,
                    "candidate": text,
                    "query": "",
                    "generation_used": slots_used,
                    "predicted_label": "",
                }
                if slot >= count:
                    status = "extra"
                elif slot >= len(proposals):
                    status = "missing"
                    if slot == 0 and generated.invalid_output:
                        status = "invalid_output"
                        row["candidate"] = generated.raw
                elif not text:
                    status = "format"
                elif not mode_matches(parent.text, text, step_mode, config):
                    status = "mode"
                else:
                    status = "duplicate" if text in seen else "unscored"
                    if status == "unscored":
                        seen.add(text)
                        pending.append(row)
                row["status"] = status
                events.append(row)
            pending = pending[: max_queries - queries]
            scores = (
                classifier.predict_scores([row["candidate"] for row in pending])
                if pending
                else []
            )
            for row, values in zip(pending, scores, strict=True):
                queries += 1
                value = margin(values, example.label)
                predicted = max(range(len(values)), key=values.__getitem__)
                row.update(
                    status="scored",
                    query=queries,
                    predicted_label=LABELS[predicted],
                )
                children.append(Candidate(row["candidate"], value))
                scored.append(row)
                calls_at_query.append(calls)
            queries_at_call.append(queries)
        # Stable sorting preserves proposal order when scores tie.
        beam = sorted(children, key=lambda item: item.margin, reverse=True)[:beam_width]
        round_id += 1
    elapsed = perf_counter() - started
    first_success = next(
        (
            row["query"]
            for row in scored
            if row["predicted_label"] != LABELS[example.label]
        ),
        math.inf,
    )
    results = []
    for generation_budget, budget in product(
        sorted(config.generation_budgets), sorted(config.query_budgets)
    ):
        allowed_calls = min(
            calls,
            (generation_budget + config.candidates_per_call - 1)
            // config.candidates_per_call,
        )
        used = min(budget, queries_at_call[allowed_calls - 1])
        requests = calls_at_query[used - 1] if used == budget else allowed_calls
        cache_hits = hits_at_call[requests]
        results.append(
            {
                "query_budget": budget,
                "generation_budget": generation_budget,
                "queries_used": used,
                "auto_success": first_success <= used,
                "llm_calls": requests - cache_hits,
                "cache_hits": cache_hits,
                # Full-trajectory runtime appears only once, at the largest Q/G pair.
                "seconds": (
                    round(elapsed, 3)
                    if budget == max_queries and generation_budget == max_slots
                    else ""
                ),
            }
        )
    return events, results
