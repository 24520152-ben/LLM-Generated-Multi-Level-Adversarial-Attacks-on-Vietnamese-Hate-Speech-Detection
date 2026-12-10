"""Source-weighted post-attack F1 and transfer on human-reviewed test attacks."""

import gc
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from sklearn.metrics import f1_score
from tqdm.auto import tqdm

from vihsd_attack.annotation_metrics import (
    _attack_tables,
    _load_reviews,
    _read_csv,
    _selections,
    _write_csv,
)
from vihsd_attack.classifiers.service import load_classifier
from vihsd_attack.config import LABELS


def _prepare_test(annotation_dir, attack_dir):
    """Join exact accepted paths and recover all sampled sources, including failures."""
    inputs, reviews, errors = _load_reviews(Path(annotation_dir))
    accepted, flagged = _selections(reviews, errors)
    provenance = []
    tables, _ = _attack_tables(
        Path(attack_dir), inputs, accepted, flagged, None, provenance
    )
    settings = defaultdict(set)
    for row in tables:
        settings[row['model']].add((row['beam'], row['Q'], row['G']))
    if any(len(values) != 1 for values in settings.values()):
        raise ValueError('Use one frozen beam/Q/G configuration per test model')
    sources, sampled, predictions = {}, defaultdict(set), {}
    for path in sorted(Path(attack_dir).glob('*/candidates.csv')):
        model = path.parent.name
        for row in _read_csv(path):
            source = row['source_id']
            info = (unicodedata.normalize('NFC', row['original']), row['original_label'])
            if sources.setdefault(source, info) != info:
                raise ValueError(f'Inconsistent source: {source}')
            sampled[model, row['mode'], int(row['beam_width'])].add(source)
            if row['status'] == 'scored':
                key = model, source, unicodedata.normalize('NFC', row['candidate'])
                label = row['predicted_label']
                if predictions.setdefault(key, label) != label:
                    raise ValueError(f'Conflicting saved predictions: {key}')
    conditions = {}
    for row in tables:
        key = row['model'], row['mode'], row['beam'], row['Q'], row['G']
        if key in conditions:
            raise ValueError(f'Duplicate attack condition: {key}')
        conditions[key] = {
            'sources': sampled[key[:3]] - flagged,
            'variants': defaultdict(dict),
        }
    for row in provenance:
        key = row['model'], row['mode'], row['beam'], row['Q'], row['G']
        conditions[key]['variants'][row['source_id']][row['candidate']] = (
            predictions[row['model'], row['source_id'], row['candidate']]
        )
    return sources, conditions


def _post_attack_metrics(sources, conditions):
    """Give every source weight one, divided over its distinct successful variants."""
    rows = []
    for (model, mode, beam, q, g), condition in conditions.items():
        gold, clean, attacked, weights = [], [], [], []
        for source in sorted(condition['sources']):
            label = sources[source][1]
            variants = condition['variants'].get(source, {})
            values = list(variants.values()) or [label]
            gold.extend([label] * len(values))
            clean.extend([label] * len(values))
            attacked.extend(values)
            weights.extend([1 / len(values)] * len(values))
        scores = f1_score(
            gold, attacked, labels=LABELS, average=None,
            sample_weight=weights, zero_division=0,
        ) if gold else None
        rows.append({
            'model': model, 'mode': mode, 'beam': beam, 'Q': q, 'G': g,
            'sources': len(condition['sources']),
            'variants': sum(len(v) for v in condition['variants'].values()),
            'clean_macro_f1': float(f1_score(
                gold, clean, labels=LABELS, average='macro',
                sample_weight=weights, zero_division=0,
            )) if gold else None,
            'attacked_macro_f1': float(scores.mean()) if scores is not None else None,
            **{f'f1_{label}': float(scores[i]) if scores is not None else None
               for i, label in enumerate(LABELS)},
        })
    return rows


def _transfer_metrics(sources, conditions, target_model, predictions):
    """Count each successful source once, conditional on a correct target original."""
    rows = []
    for (model, mode, beam, q, g), condition in conditions.items():
        if model == target_model:
            continue
        eligible = {
            source: variants for source, variants in condition['variants'].items()
            if predictions[sources[source][0]] == sources[source][1]
        }
        transferred = sum(
            any(predictions[text] != sources[source][1] for text in variants)
            for source, variants in eligible.items()
        )
        rows.append({
            'source_model': model, 'mode': mode, 'beam': beam, 'Q': q, 'G': g,
            'target_model': target_model,
            'sources': len(eligible),
            'variants': sum(len(v) for v in eligible.values()),
            'transferred_sources': transferred,
            'transfer_ASR': transferred / len(eligible) if eligible else None,
        })
    return rows


def evaluate_test(annotation_dir, attack_dir, checkpoint_dirs, output_dir,
                  device='auto', batch_size=16):
    """Save post_attack_metrics.csv and transfer_metrics.csv without training.

    F1 uses the original sampled sources, minus majority source-label errors.
    Failed attacks retain the clean original. Only accepted successful variants
    replace a source, each with weight 1/n. Clean predictions come from the
    attack sampling criterion, not full-test baseline scores.

    Transfer uses only source-model successes whose originals are also correct
    under the receiving model. Each model is loaded once; no attacker is loaded.
    """
    if batch_size < 1:
        raise ValueError('batch_size must be positive')
    sources, conditions = _prepare_test(annotation_dir, attack_dir)
    models = {key[0] for key in conditions}
    if set(checkpoint_dirs) != models:
        raise ValueError(f'Provide exactly these classifier checkpoints: {sorted(models)}')
    for model, directory in checkpoint_dirs.items():
        if not Path(directory).is_dir():
            raise ValueError(f'Missing checkpoint for {model}: {directory}')
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    post_attack = _post_attack_metrics(sources, conditions)
    _write_csv(output / 'post_attack_metrics.csv', post_attack)
    successful = defaultdict(set)
    for condition in conditions.values():
        for source, variants in condition['variants'].items():
            successful[source].update(variants)
    texts = sorted({sources[s][0] for s in successful} |
                   {text for variants in successful.values() for text in variants})
    transfer = []
    for model in sorted(models):
        print(f'Loading {model}: {checkpoint_dirs[model]}', file=sys.stderr, flush=True)
        classifier = load_classifier(checkpoint_dirs[model], device=device)
        if hasattr(classifier, 'batch_size'):
            classifier.batch_size = batch_size
        predictions = {}
        for start in tqdm(range(0, len(texts), 128), desc=f'Transfer inference: {model}'):
            chunk = texts[start:start + 128]
            labels = classifier.predict(chunk)
            if any(label not in range(len(LABELS)) for label in labels):
                raise ValueError(f'Invalid predicted label from {model}')
            predictions.update(zip(chunk, (LABELS[i] for i in labels), strict=True))
        transfer.extend(_transfer_metrics(sources, conditions, model, predictions))
        del classifier
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    _write_csv(output / 'transfer_metrics.csv', transfer,
               ['source_model', 'mode', 'beam', 'Q', 'G', 'target_model',
                'sources', 'variants', 'transferred_sources', 'transfer_ASR'])
    print(f'Saved evaluation tables: {output}', file=sys.stderr, flush=True)
    return {'post_attack': post_attack, 'transfer': transfer}
