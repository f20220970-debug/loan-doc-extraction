"""Field-level precision, recall and F1 against gold labels."""
from collections import defaultdict
from datetime import date


def norm(v):
    if v is None:
        return None
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, str):
        return " ".join(v.split()).lower()
    return v


def score(predictions: list[dict], golds: list[dict]) -> dict:
    """predictions and golds are parallel lists of {field: value}."""
    tp = fp = fn = 0
    per_field = defaultdict(lambda: [0, 0, 0])
    for pred, gold in zip(predictions, golds):
        for name in set(pred) | set(gold):
            p, g = norm(pred.get(name)), norm(gold.get(name))
            if p is not None and p == g:
                tp += 1; per_field[name][0] += 1
            else:
                if p is not None:
                    fp += 1; per_field[name][1] += 1
                if g is not None:
                    fn += 1; per_field[name][2] += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fields = {}
    for name, (t, f_p, f_n) in sorted(per_field.items()):
        p_ = t / (t + f_p) if t + f_p else 0.0
        r_ = t / (t + f_n) if t + f_n else 0.0
        fields[name] = round(2 * p_ * r_ / (p_ + r_), 3) if p_ + r_ else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3), "per_field": fields}
