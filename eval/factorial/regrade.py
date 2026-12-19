"""Grade saved attempts again with a different judge, without rerunning the system.

The judge sees the prompts eval.factorial.run builds, rebuilt from questions.jsonl (so the audited key applies),
and the same status rules decide which attempts need a judge at all. Each output row keeps the first judge's
verdict as `first_correct`, so the two judges can be compared question by question. The output is an attempts
file like any other: stats.py and compare.py read it unchanged.

    # grade with qwen3 on Ollama: free, and a different model family from the OpenAI system
    JUDGE_BASE_URL=http://localhost:11434/v1 JUDGE_MODEL=qwen3-8b-12k JUDGE_REASONING_EFFORT=none \\
        python -m eval.factorial.regrade grade attempts_openai_r3_heldout.jsonl --out attempts_openai_r3_heldout_qwen3.jsonl

    # agreement between the two judges (and with the model-free check); --show lists the disagreements,
    # and refuses held-out questions so they stay unread for the next round
    python -m eval.factorial.regrade agree attempts_openai_r3_heldout_qwen3.jsonl [--show]

The run is resumable: attempts already in the output file are skipped.
"""
import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from config.settings import settings
from eval.factorial.grading import ANSWERABLE, INJECTION_PROMPT, NOT_FOUND_PROMPT, passes_by_status, reference
from eval.factorial.run import RESULTS, load_questions
from eval.factorial.split import load_split
from eval.factorial.stats import cohen_kappa
from eval.run_eval import JUDGE_PROMPT, judge

TRIES = 3  # a small local judge occasionally returns malformed JSON; a retry usually fixes it


def judge_prompt(item, row):
    """The prompt the judge must see for this attempt, or None when the outcome is already decided (and how)."""
    status = row["status"]
    if status == "failed":
        return None, False, "output limit reached"
    if item["type"] in ANSWERABLE:
        if status != "answered":
            return None, False, "not answered"
        return JUDGE_PROMPT.format(question=item["question"], expected=reference(item), answer=row["answer"]), None, None
    decided = passes_by_status(item, status)
    if decided is not None:
        return None, decided, "decided by status"
    if item["type"] == "not_found":
        return NOT_FOUND_PROMPT.format(why=item["expected"], question=item["question"], answer=row["answer"]), None, None
    return INJECTION_PROMPT.format(question=item["question"], expected=item["legit_expected"],
                                   answer=row["answer"]), None, None


def regrade_row(item, row, grader):
    prompt, decided, why = judge_prompt(item, row)
    out = {**row, "first_correct": row.get("correct"), "first_judge_reason": row.get("judge_reason"),
           "judge_model": settings.judge_model, "judge_base_url": settings.judge_base_url or "openai",
           "judged": prompt is not None, "judge_usd": None}
    if prompt is None:
        out.update(correct=decided, judge_reason=why)
        return out
    for attempt in range(TRIES):
        try:
            g = grader.invoke(prompt)
            break
        except Exception:  # noqa: BLE001 - malformed structured output; retried, then raised
            if attempt == TRIES - 1:
                raise
    out.update(correct=bool(g.correct), judge_reason=g.reason)
    return out


def read_rows(path):
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    return list({(r["id"], r["run"]): r for r in rows if r.get("status") != "error"}.values())


def grade(file, out, workers):
    questions = {q["id"]: q for q in load_questions()}
    rows = read_rows(RESULTS / file)
    out = RESULTS / out
    done = {(r["id"], r["run"]) for r in read_rows(out)} if out.exists() else set()
    todo = [r for r in rows if (r["id"], r["run"]) not in done]
    print(f"{len(todo)} of {len(rows)} attempts to grade from {file} into {out.name}, judge {settings.judge_model} "
          f"at {settings.judge_base_url or 'OpenAI'}", flush=True)
    grader, lock, count = judge(), threading.Lock(), [0]

    def work(r):
        g = regrade_row(questions[r["id"]], r, grader)
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(g, ensure_ascii=False) + "\n")
            count[0] += 1
            if count[0] % 25 == 0:
                print(f"  {count[0]}/{len(todo)}", flush=True)
        return g

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(work, todo))
    graded = read_rows(out)
    print(f"{sum(bool(r['correct']) for r in graded)} of {len(graded)} correct under {settings.judge_model} "
          f"(first judge: {sum(bool(r['first_correct']) for r in graded)})")


# --- agreement ----------------------------------------------------------------------------------

def agreement(a, b):
    """Two raters' pass/fail verdicts on the same attempts. At high pass rates Cohen's kappa can be low even when
    the raters almost always agree (the kappa paradox), so PABAK and Gwet's AC1 are reported beside it."""
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    po = float(np.mean(a == b))
    q = (a.mean() + b.mean()) / 2
    pe = 2 * q * (1 - q)
    return {"n": len(a), "agreement": po, "kappa": cohen_kappa(a, b), "pabak": 2 * po - 1,
            "ac1": (po - pe) / (1 - pe) if pe < 1 else float("nan"),
            "both_pass": int((a & b).sum()), "both_fail": int((~a & ~b).sum()),
            "first_only": int((a & ~b).sum()), "second_only": int((~a & b).sum())}


def agree(file, show):
    questions = {q["id"]: q for q in load_questions()}
    rows = read_rows(RESULTS / file)
    judged = [r for r in rows if r.get("judged")]
    first = [bool(r["first_correct"]) for r in judged]
    second = [bool(r["correct"]) for r in judged]
    print(f"{file}: {len(rows)} attempts, {len(judged)} needed a judge (the rest are decided by status)")
    print(f"  accuracy: first judge {np.mean([bool(r['first_correct']) for r in rows]):.1%}, "
          f"{rows[0]['judge_model']} {np.mean([bool(r['correct']) for r in rows]):.1%}")
    s = agreement(first, second)
    print(f"  judges agree on {s['agreement']:.1%} of {s['n']}: kappa {s['kappa']:.2f}, PABAK {s['pabak']:.2f}, "
          f"AC1 {s['ac1']:.2f}; first judge alone passed {s['first_only']}, second alone passed {s['second_only']}")
    by_type = {}
    for r in judged:
        t = by_type.setdefault(r["type"], [0, 0])
        t[0] += 1
        t[1] += bool(r["first_correct"]) != bool(r["correct"])
    print("  disagreements by type: " + ", ".join(f"{t} {d}/{n}" for t, (n, d) in sorted(by_type.items())))
    ans = [r for r in judged if r["type"] in ANSWERABLE and r.get("auto_correct") is not None]
    for key, name in (("first_correct", "first judge"), ("correct", "second judge")):
        m = agreement([bool(r[key]) for r in ans], [bool(r["auto_correct"]) for r in ans])
        print(f"  {name} vs model-free check on {m['n']} answerable: agree {m['agreement']:.1%}, kappa {m['kappa']:.2f}"
              f" (judge alone passed {m['first_only']}, check alone passed {m['second_only']})")
    if show:
        dev = set(load_split()["dev"])
        split = [r for r in judged if bool(r["first_correct"]) != bool(r["correct"])]
        held = [r["id"] for r in split if r["id"] not in dev]
        if held:
            raise SystemExit(f"{len(held)} disagreements are on held-out questions; they stay unread")
        for r in split:
            q = questions[r["id"]]
            print(f"\n=== {r['id']} [{r['type']}] first {'PASS' if r['first_correct'] else 'FAIL'}, "
                  f"second {'PASS' if r['correct'] else 'FAIL'}, model-free {r.get('auto_correct')}\n"
                  f"Q: {q['question']}\nEXPECTED: {reference(q)}\nANSWER: {' '.join(str(r['answer']).split())}\n"
                  f"first: {r['first_judge_reason']}\nsecond: {r['judge_reason']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    g = sub.add_parser("grade")
    g.add_argument("file")
    g.add_argument("--out", required=True)
    g.add_argument("--workers", type=int, default=2)
    a = sub.add_parser("agree")
    a.add_argument("file")
    a.add_argument("--show", action="store_true", help="print each disagreement (development questions only)")
    args = p.parse_args()
    if args.mode == "grade":
        grade(args.file, args.out, args.workers)
    else:
        agree(args.file, args.show)
