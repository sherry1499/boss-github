from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .evaluate import run_full


def main() -> None:
    p = argparse.ArgumentParser(description="Literature Agent QA evaluation DEMO")
    sub = p.add_subparsers(dest="cmd", required=True)

    ev = sub.add_parser("evaluate", help="Run metrics + critical case checks on one agent JSON")
    ev.add_argument("--agent-response", type=Path, required=True)
    ev.add_argument("--qrels", type=Path, default=None)
    ev.add_argument("--fixtures", type=Path, default=None, help="critical_cases.yaml")
    ev.add_argument("--judge", action="store_true", help="Call LLM judge if API key set")
    ev.add_argument("--out", type=Path, default=None)

    args = p.parse_args()
    if args.cmd == "evaluate":
        root = Path(__file__).resolve().parents[1]
        qrels = args.qrels or (root / "fixtures" / "qrels.json")
        fixtures = args.fixtures or (root / "fixtures" / "critical_cases.yaml")
        result = run_full(args.agent_response, qrels, fixtures, run_judge=args.judge)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            args.out.write_text(text, encoding="utf-8")
        else:
            print(text)


if __name__ == "__main__":
    main()
    sys.exit(0)
