"""
TruthLens 2.7 Human Bilingual Annotation & Adjudication Workflow CLI
--------------------------------------------------------------------
Provides a strict, reproducible CLI for independent human annotators to populate,
adjudicate, and validate the 500-example English / Kannada / Code-Mixed benchmark
(`data/benchmarks/bilingual_500_annotation_template.csv`).

INTEGRITY RULES ENFORCED BY CODE:
  1. Requires two distinct human annotator IDs (`annotator_1_id != annotator_2_id`).
  2. Rejects duplicate claim text across rows.
  3. Rejects event-cluster leakage across train/val/test splits.
  4. Requires adjudication notes & adjudicator ID whenever annotators disagree.
  5. NEVER generates synthetic annotations.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from experiments.evaluate_truthlens_26_bilingual_benchmark import (
    BENCH_CSV_PATH,
    BENCH_SCHEMA_PATH,
    audit_500_human_benchmark,
)


def cmd_status() -> int:
    audit = audit_500_human_benchmark(BENCH_CSV_PATH, BENCH_SCHEMA_PATH)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


def cmd_add_entry(args: argparse.Namespace) -> int:
    schema = json.loads(BENCH_SCHEMA_PATH.read_text(encoding="utf-8"))
    valid_classes = set(schema["required_classes"])
    cols = schema["required_columns"]

    if args.annotator_1_id.strip() == args.annotator_2_id.strip():
        print("ERROR: annotator_1_id and annotator_2_id must be two independent human annotators.", file=sys.stderr)
        return 2
    if args.annotator_1_label not in valid_classes or args.annotator_2_label not in valid_classes or args.gold_verdict not in valid_classes:
        print(f"ERROR: Labels must be one of {sorted(valid_classes)}", file=sys.stderr)
        return 2
    disagreement = args.annotator_1_label != args.annotator_2_label
    if disagreement and (not args.adjudicator_id or not args.adjudication_notes):
        print("ERROR: Disagreements require --adjudicator-id and --adjudication-notes.", file=sys.stderr)
        return 2

    with BENCH_CSV_PATH.open("r", encoding="utf-8") as fh:
        existing = list(csv.DictReader(fh))
    if any((r.get("claim_text") or "").strip().lower() == args.claim_text.strip().lower() for r in existing):
        print("ERROR: Duplicate claim_text detected; refusing to insert duplicate row.", file=sys.stderr)
        return 2
    for r in existing:
        if (r.get("event_cluster_id") or "").strip() == args.event_cluster_id.strip() and (r.get("split") or "").strip() != args.split.strip():
            print("ERROR: Event-disjoint split violation detected for this event_cluster_id.", file=sys.stderr)
            return 2

    new_row = {
        "claim_id": args.claim_id,
        "language": args.language,
        "split": args.split,
        "event_cluster_id": args.event_cluster_id,
        "publisher_group": args.publisher_group,
        "claim_source_publisher": args.publisher,
        "claim_date": args.claim_date,
        "event_date": args.event_date,
        "claim_text": args.claim_text.strip(),
        "supporting_evidence_urls": args.supporting_urls or "",
        "contradicting_evidence_urls": args.contradicting_urls or "",
        "annotator_1_id": args.annotator_1_id.strip(),
        "annotator_1_label": args.annotator_1_label,
        "annotator_2_id": args.annotator_2_id.strip(),
        "annotator_2_label": args.annotator_2_label,
        "disagreement_flag": "true" if disagreement else "false",
        "adjudicator_id": args.adjudicator_id or "",
        "gold_verdict": args.gold_verdict,
        "adjudication_notes": args.adjudication_notes or "",
    }
    with BENCH_CSV_PATH.open("a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writerow(new_row)
    print(f"OK appended human-annotated claim {args.claim_id}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="TruthLens 500-Claim Bilingual Human Annotation CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Audit completion, Cohen's kappa, and event-disjoint split hygiene")

    add_p = sub.add_parser("add", help="Append a verified dual-human-annotated claim row")
    add_p.add_argument("--claim-id", required=True)
    add_p.add_argument("--language", choices=["en", "kn", "mixed"], required=True)
    add_p.add_argument("--split", choices=["train", "val", "test"], required=True)
    add_p.add_argument("--event-cluster-id", required=True)
    add_p.add_argument("--publisher-group", required=True)
    add_p.add_argument("--publisher", required=True)
    add_p.add_argument("--claim-date", required=True)
    add_p.add_argument("--event-date", required=True)
    add_p.add_argument("--claim-text", required=True)
    add_p.add_argument("--supporting-urls", default="")
    add_p.add_argument("--contradicting-urls", default="")
    add_p.add_argument("--annotator-1-id", required=True)
    add_p.add_argument("--annotator-1-label", required=True)
    add_p.add_argument("--annotator-2-id", required=True)
    add_p.add_argument("--annotator-2-label", required=True)
    add_p.add_argument("--adjudicator-id", default="")
    add_p.add_argument("--gold-verdict", required=True)
    add_p.add_argument("--adjudication-notes", default="")

    args = parser.parse_args()
    if args.command == "status":
        return cmd_status()
    return cmd_add_entry(args)


if __name__ == "__main__":
    raise SystemExit(main())
