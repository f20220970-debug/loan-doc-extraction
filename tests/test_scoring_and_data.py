import json

from data.generate import main as generate
from extractor import baseline
from extractor.pdf import read_text
from extractor.scoring import score


def test_scoring_counts_tp_fp_fn():
    res = score([{"a": 1, "b": 2}], [{"a": 1, "b": 3, "c": 4}])
    assert res["precision"] == 0.5 and round(res["recall"], 3) == 0.333


def test_generated_docs_contain_gold_values(tmp_path):
    generate(str(tmp_path), n=6)
    labels = [json.loads(l) for l in (tmp_path / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(labels) == 6
    for l in labels:
        text = read_text(tmp_path / l["file"])
        name_field = {"salary_slip": "employee_name", "bank_statement": "account_holder", "kyc": "full_name"}[l["doc_type"]]
        assert l["fields"][name_field] in text


def test_baseline_runs_on_every_doc_type(tmp_path):
    generate(str(tmp_path), n=3)
    for l in (json.loads(x) for x in (tmp_path / "labels.jsonl").read_text(encoding="utf-8").splitlines()):
        out = baseline.extract(l["doc_type"], read_text(tmp_path / l["file"]))
        assert isinstance(out, dict)
