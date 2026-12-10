"""Scores the regex baseline and the grounded LLM extractor on the 60 documents.

    python -m eval.run_eval --baseline-only
    python -m eval.run_eval                  # needs OPENAI_API_KEY or OPENAI_BASE_URL
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from data.generate import main as generate
from extractor import baseline
from extractor.pdf import read_text
from extractor.scoring import score

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "data" / "docs"


def load():
    if not (DOCS / "labels.jsonl").exists():
        generate(str(DOCS))
    return [json.loads(l) for l in (DOCS / "labels.jsonl").read_text(encoding="utf-8").splitlines()]


def report(name, result):
    print(f"\n{name}: precision {result['precision']:.3f}  recall {result['recall']:.3f}  F1 {result['f1']:.3f}")
    worst = sorted(result["per_field"].items(), key=lambda kv: kv[1])[:5]
    print("  weakest fields: " + ", ".join(f"{k} {v:.2f}" for k, v in worst))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-only", action="store_true")
    ap.add_argument("--model", default=None)
    args = ap.parse_args()

    labels = load()
    texts = [read_text(DOCS / l["file"]) for l in labels]
    golds = [l["fields"] for l in labels]

    base_preds = [baseline.extract(l["doc_type"], t) for l, t in zip(labels, texts)]
    report("regex baseline", score(base_preds, golds))
    if args.baseline_only:
        return

    from extractor.llm_extractor import LLMExtractor
    ex = LLMExtractor(args.model)
    preds, rejected = [], []
    for l, t in zip(labels, texts):
        out = ex.extract(l["doc_type"], t)
        preds.append(out.fields)
        rejected.append({"file": l["file"], **out.rejected})
    result = score(preds, golds)
    report("grounded LLM", result)
    n_rej = sum(len(r) - 1 for r in rejected)
    print(f"  fields rejected by grounding or schema: {n_rej}")

    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"run_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps({"result": result, "rejected": rejected}, indent=2, default=str), encoding="utf-8")
    print(f"  details: {path}")


if __name__ == "__main__":
    main()
