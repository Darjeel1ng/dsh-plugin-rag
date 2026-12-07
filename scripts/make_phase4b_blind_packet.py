#!/usr/bin/env python3
"""Build the Phase 4B final English blind-review packet (36 questions x 2 arms).

The packet is the *only* review input for the semantic adjudication:

* the English question and its scoring points (the revised annotation facts),
* the complete answer as generated, plus whether it hit the 280-token cap,
* every passage actually sent to the model, with its citation number.

It deliberately hides arm identity (v1/v2), the old rule verdicts, the old
scores, error labels, chunk ids, selection strategy and retrieval metadata.

Arm identity per question is a fixed-seed shuffle of the two arms.  The mapping
is written to a **separate** file (`BLIND_MAPPING.json`) and is not needed to
read the packet; the adjudication is keyed by question id + System A/B, and the
mapping is opened only after the verdicts are frozen.

    python scripts/make_phase4b_blind_packet.py
    python scripts/make_phase4b_blind_packet.py --out-dir results/phase4b_final_en
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

REV = os.path.join(dsrlib.RESULTS, "phase4b_revision")
RECORDS = os.path.join(dsrlib.RESULTS, "phase4b", "records")
DEFAULT_OUT = os.path.join(dsrlib.RESULTS, "phase4b_final_en")
SALT = "phase4b-final-en-blind-v1"
ARMS = ("v1", "v2")


def assignment(question_id: str) -> tuple[dict[str, str], str]:
    """Deterministic per-question shuffle; returns (A/B -> arm, hash)."""
    h = hashlib.sha256(f"{SALT}:{question_id}".encode("utf-8")).hexdigest()
    rng = random.Random(int(h[:16], 16))
    shuffled = list(ARMS)
    rng.shuffle(shuffled)
    return {"A": shuffled[0], "B": shuffled[1]}, h


def _load_english_rows(path: str) -> list[dict]:
    rows = [r for r in dsrlib.read_jsonl(path) if r.get("split", "eval") == "eval"]
    # The final English scope is exactly the 36 English dev eval questions.
    for r in rows:
        if any("\u4e00" <= c <= "\u9fff" for c in r["question"]):
            raise SystemExit(f"CJK question in English scope: {r['question_id']}")
    qids = [r["question_id"] for r in rows]
    if len(qids) != len(set(qids)):
        raise SystemExit("duplicate question ids in dev set")
    if len(rows) != 36:
        raise SystemExit(f"expected 36 English eval questions, got {len(rows)}")
    return rows


def _fmt_scoring_points(row: dict) -> list[str]:
    lines = []
    for f in row["facts"]:
        line = f"- **{f['id']}** `{f['repo']}` — {f.get('asks', '')}"
        lines.append(line)
        if f.get("quote"):
            q = " ".join(f["quote"].split())
            lines.append(f"  - frozen README support: `{q[:300]}`")
        if f.get("suf"):
            lines.append(f"  - evidence boundary: {f['suf']}")
    for u in row.get("unknowns") or []:
        lines.append(f"- **{u['id']}** `{u.get('repo', '')}` — unknown condition: "
                     f"{u.get('topic', '')}")
        lines.append("  - scoring: say whether the provided passages state this condition, "
                     "whether the plugin supports it, or the answer does not address it.")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-set", default=os.path.join(REV, "dev_set_revised.jsonl"))
    ap.add_argument("--records", default=RECORDS)
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    ap.add_argument("--packet", default="BLIND_PACKET.md")
    ap.add_argument("--mapping", default="BLIND_MAPPING.json")
    args = ap.parse_args()

    rows = _load_english_rows(args.dev_set)
    dsrlib.ensure_dir(args.out_dir)

    mapping_payload = {
        "phase": "phase4b-final-en/blind-v1",
        "salt": SALT,
        "note": "A/B -> arm. Separate from the packet; open only after verdicts are frozen.",
        "questions": {},
    }
    out = [
        "# Phase 4B final English blind review packet",
        "",
        "36 English dev questions, two systems per question, 280 output-token cap.",
        "System A/B are a fixed per-question shuffle; the mapping is in a separate file.",
        "Review only: question, scoring points, full answer, passages actually sent, citation numbers.",
        "No rule verdicts, old scores, error labels or arm names are included.",
        "",
    ]
    counts = {"A=v1": 0, "A=v2": 0}
    seen = set()
    for row in rows:
        qid = row["question_id"]
        if qid in seen:
            raise SystemExit(f"duplicate question {qid}")
        seen.add(qid)
        m, h = assignment(qid)
        if m["A"] == "v1":
            counts["A=v1"] += 1
        else:
            counts["A=v2"] += 1
        mapping_payload["questions"][qid] = {
            "A": m["A"], "B": m["B"], "hash": h,
            "category": row["category"],
        }
        rec_path = os.path.join(args.records, f"{qid}.json")
        if not os.path.isfile(rec_path):
            raise SystemExit(f"missing record {rec_path}")
        with open(rec_path, "r", encoding="utf-8") as fh:
            rec = json.load(fh)
        out.append(f"\n## {qid} — {row['category']}")
        out.append("")
        out.append(f"**Question.** {row['question']}")
        out.append("")
        out.append("**Scoring points.**")
        out.extend(_fmt_scoring_points(row))
        out.append("")
        for label in ("A", "B"):
            arm = m[label]
            block = rec["arms"][arm]
            gen = block["generation"]
            status = "truncated at the 280-token cap" if gen.get("finish_reason") == "length" \
                else "finished normally"
            out.append(f"### System {label}")
            out.append("")
            out.append(f"Answer status: {status}.")
            out.append("")
            out.append("**Full answer.**")
            out.append("")
            out.append("```text")
            out.append((gen.get("text") or "").rstrip())
            out.append("```")
            out.append("")
            out.append("**Passages actually sent (with citation numbers).**")
            out.append("")
            for b in block["evidence"]:
                trunc = " [sent text truncated]" if b.get("truncated") else ""
                out.append(f"[{b['cite']}] `{b['repo']}` — {b.get('heading_path') or ''}{trunc}")
                out.append("")
                out.append("```text")
                out.append((b.get("quote") or "").rstrip())
                out.append("```")
                out.append("")
    packet_path = os.path.join(args.out_dir, args.packet)
    with open(packet_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    mapping_payload["counts"] = counts
    mapping_payload["questions_n"] = len(seen)
    mapping_payload["validation"] = {
        "both_mappings_present": counts["A=v1"] > 0 and counts["A=v2"] > 0,
        "questions": len(seen),
    }
    if not mapping_payload["validation"]["both_mappings_present"]:
        raise SystemExit(f"BAD BLIND MAPPING: {counts}")
    dsrlib.write_json(os.path.join(args.out_dir, args.mapping), mapping_payload)
    print(f"packet: {packet_path} ({os.path.getsize(packet_path):,} bytes), "
          f"{len(seen)} questions, {counts}")
    print(f"mapping: {os.path.join(args.out_dir, args.mapping)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
