#!/usr/bin/env python3
"""Rubric Judging Method: several models search once, then a blind panel votes on what they find.

Usage: rubric_vote.py --config <run_dir>/config.json   (outputs go beside the config; rerun to resume)
Config: draft, end_line, rubric_files, context_files, rulings, workers {claude, codex, agy},
        finders: [names from MODELS, a name may repeat], judges: [distinct names from MODELS], passes: votes per judge,
        previous: null for a first check, or {draft, results} of the last check to search only changed passages,
        bundles: [{name, scope: passage|section|cross, rubrics: [ids], files: [companion files]}]
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import random
import re
import subprocess
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

Json = dict[str, Any]
MODELS: dict[str, tuple[str, str, str | None]] = {
    "opus": ("claude", "opus", "medium"),
    "astra": ("codex", "gpt-6.3-astra", "medium"),
    "neon": ("agy", "gemini-4-neon-medium", None),
    "carbon": ("agy", "gemini-4-carbon-medium", None),
    "helium": ("agy", "gemini-api://agy-undetected/gemini-helium", "medium"),
    "haiku": ("claude", "haiku", None),
    "sonnet": ("claude", "sonnet", "medium"),
}
SENTENCE_END = r"(?<=[.?!])\s+(?=[A-Z])"
MISQUOTE_OVERLAP = 0.8
RETRY_WAIT_S = 30
WORD_BUDGET = 2800
FLAGS_PER_CALL, DECOYS_PER_CALL = 18, 2


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def rubric_text(rubric_id: str, files: list[Path]) -> str:
    """Return a rubric's full heading block, or its table row with the table header."""
    for path in files:
        lines = path.read_text(encoding="utf-8").splitlines()
        header = ""
        for i, line in enumerate(lines):
            if line.startswith("| ID"):
                header = line
            if re.match(rf"\|\s*\**{rubric_id}\**\s*\|", line):
                return f"{header}\n{line}"
            if re.match(rf"#+ {rubric_id}\b", line):
                end = next((j for j in range(i + 1, len(lines)) if re.match(r"#+ |---", lines[j])), len(lines))
                return "\n".join(lines[i:end]).strip()
    raise ValueError(f"Rubric {rubric_id} not found")


def line_numbers(text: str) -> set[int]:
    return {int(n) for n in re.findall(r"^L(\d+): ", text, re.MULTILINE)}


def make_chunks(lines: list[str], n_rubrics: int, wanted: set[int]) -> list[str]:
    """Split the paragraphs and tables that contain a wanted line into balanced chunks within the word budget."""
    blocks: list[list[str]] = [[]]
    for number, line in enumerate(lines, 1):
        if line.strip():
            blocks[-1].append(f"L{number}: {line}")
        elif blocks[-1] and not re.match(r"L\d+: (#|\*\*(Table|Figure))", blocks[-1][-1]):
            blocks.append([])
    texts = [t for t in ("\n".join(b) for b in blocks) if line_numbers(t) & wanted]
    if not texts:
        return []
    sizes = [len(t.split()) for t in texts]
    count = math.ceil(sum(sizes) * n_rubrics / WORD_BUDGET)
    while True:
        limit, chunks, used = sum(sizes) / count * 1.05, [[]], 0  # type: ignore[var-annotated]
        for text, size in zip(texts, sizes):
            if used and used + size > max(limit, 1):
                chunks.append([])
                used = 0
            chunks[-1].append(text)
            used += size
        joined = ["\n\n".join(c) for c in chunks]
        if all(len(c.split()) * n_rubrics <= WORD_BUDGET for c in joined) or count >= len(texts):
            return joined
        count += 1


def sentences(lines: list[str]) -> list[tuple[int, str]]:
    out = []
    for number, line in enumerate(lines, 1):
        if line.strip() and not re.match(r"#|!\[|\|", line):
            out += [(number, s) for s in re.split(SENTENCE_END, line) if len(s.split()) >= 8]
    return out


def parse_json(raw: str) -> Json:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON in reply: {raw[:200]}")
    return dict(json.loads(match.group(0)))


def run_model(name: str, prompt: str) -> tuple[str, Json]:
    provider, model, effort = MODELS[name]
    stdin: str | None = prompt
    if provider == "claude":
        cmd = ["claude", "-p", "--model", model, "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--output-format", "json"]
        cmd += ["--effort", effort] if effort else []
    elif provider == "codex":
        cmd = ["codex", "exec", "--json", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "-m", model]
        cmd += ["-c", f'model_reasoning_effort="{effort}"', "-"]
    else:
        cmd = ["agy-mp", "--model", model, "--disable-slash-commands", "--output-format", "json"]
        cmd += (["--effort", effort] if effort else []) + [f"-p={prompt}"]
        stdin = None
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run(cmd, input=stdin or "", capture_output=True, text=True, timeout=900, cwd=empty)
    if proc.returncode != 0:
        raise RuntimeError(f"{name} failed: {(proc.stderr + proc.stdout)[-400:]}")
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    if provider == "claude":
        if events[-1].get("is_error"):
            raise RuntimeError(f"{name} failed: {str(events[-1])[:400]}")
        return str(events[-1]["result"]), {"usage": events[-1].get("usage"), "cost_usd": events[-1].get("total_cost_usd")}
    if provider == "agy":
        if events[-1].get("status") != "SUCCESS":
            raise RuntimeError(f"{name} failed: {events[-1].get('error')}")
        return str(events[-1]["response"]), {"usage": events[-1].get("usage")}
    items = [e["item"] for e in events if e.get("type") == "item.completed"]
    used = [i["type"] for i in items if i["type"] not in ("agent_message", "reasoning", "error")]
    if used:
        raise RuntimeError(f"{name} used a tool: {used}")
    return str([i["text"] for i in items if i["type"] == "agent_message"][-1]), {"usage": [e["usage"] for e in events if "usage" in e][-1]}


def ask(name: str, prompt: str, path: Path, check: Callable[[Json], Any], tries: int = 3) -> Any:
    """Return a validated reply; an invalid or failed reply is repeated, never treated as empty."""
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["prompt"] != prompt:
            raise ValueError(f"Inputs changed since this call was saved, use a new run folder: {path}")
        return check(saved["reply"])
    error: Exception | None = None
    for attempt in range(1, tries + 1):
        try:
            raw, meta = run_model(name, prompt)
            reply = parse_json(raw)
            result = check(reply)
        except (RuntimeError, ValueError, KeyError, TypeError, IndexError, subprocess.TimeoutExpired) as exc:
            error = exc
            print(f"FAILED {attempt}/{tries} {path.parent.parent.name}/{path.name}: {str(exc)[-300:]}", flush=True)
            if attempt < tries:
                time.sleep(RETRY_WAIT_S * attempt)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": MODELS[name], **meta, "prompt": prompt, "raw": raw, "reply": reply}, indent=1), encoding="utf-8")
        print(f"ok {path.name}", flush=True)
        return result
    raise RuntimeError(f"{path.name} failed {tries} times. Ask the human operator how to proceed; do not skip or replace {name} yourself. {str(error)[:400]}")


def find_prompt(bundle: Json, rubrics: str, text: str, shared: str) -> str:
    wide = (
        "Another reviewer already checks single sentences. Report only problems that need the whole text"
        + (" and the companion files" if bundle["scope"] == "cross" else "")
        + ": something missing, repeated, inconsistent, or mismatched. When something is missing, leave quote empty and say what is missing and where it belongs.\n"
    )
    return (
        "You are reviewing an academic draft against the rubrics below. Find every violation, including subtle ones. "
        "Work through the text sentence by sentence; for each sentence, identify the subject, its verb, and who acts. "
        "A separate panel will reject false alarms, so report a doubtful case rather than leave it out.\n"
        + (wide if bundle["scope"] != "passage" else "")
        + f"\n=== RUBRICS ===\n{rubrics}\n\n{shared}\n\n=== DRAFT (Ln: marks line n) ===\n{text}\n\n"
        'Return ONLY JSON: {"flags": [{"rubric": "ID", "line": 12, "quote": "exact words from the draft", "problem": "one sentence"}]}'
    )


def check_flags(bundle: Json) -> Callable[[Json], list[Json]]:
    def check(reply: Json) -> list[Json]:
        return [
            {"rubric": str(f["rubric"]), "line": int(f["line"] or 0), "quote": str(f.get("quote") or ""), "problem": str(f["problem"])}
            for f in reply["flags"]
            if str(f["rubric"]) in bundle["rubrics"]
        ]

    return check


def quote_exists(quote: str, sources: str) -> bool:
    # A quote may skip words with an ellipsis; every part must exist.
    parts = [normalize(p) for p in re.split(r"\.\.\.|…|\[\.*\]", quote)]
    return any(parts) and all(p in sources for p in parts)


def check_quote(flag: Json, scope: str, sources: str, lines: list[str]) -> Json | None:
    """Return the flag, the flag with a misquote corrected from its line, or None when the passage does not exist."""
    if not flag["quote"].strip():
        return flag if scope != "passage" else None
    if quote_exists(flag["quote"], sources):
        return flag
    words = normalize(flag["quote"]).split()
    if not words or not 1 <= flag["line"] <= len(lines):
        return None

    def overlap(sentence: str) -> float:
        present = set(normalize(sentence).split())
        return sum(w in present for w in words) / len(words)

    best = max(re.split(SENTENCE_END, lines[flag["line"] - 1]), key=overlap)
    return {**flag, "quote": best, "misquoted": flag["quote"]} if overlap(best) >= MISQUOTE_OVERLAP else None


def carry_over(previous: Json, rubrics: list[str], lines: list[str], searched: set[int]) -> tuple[list[Json], list[Json]]:
    """Split earlier open passage flags into those still in unsearched text and those whose text is gone or searched again."""
    kept: list[Json] = []
    closed: list[Json] = []
    for r in previous["results"]:
        for x in r["items"]:
            if r["bundle"]["scope"] != "passage" or x["rubric"] not in rubrics or x["result"] == "rejected":
                continue
            line = next((n for n, t in enumerate(lines, 1) if n not in searched and quote_exists(x["quote"], normalize(t))), None)
            if line is None:
                closed.append(x)
            else:
                kept.append({**x, "id": f"C{len(kept) + 1:03d}", "line": line, "carried": True})
    return kept, closed


def merge(flags: list[Json], path: Path, model: str) -> list[Json]:
    """Let one model decide which flags describe the same problem; return one item per problem."""
    if not flags:
        return []
    listing = [{"n": n, **{k: f[k] for k in ("rubric", "line", "quote", "problem")}} for n, f in enumerate(flags)]
    prompt = (
        "Group review flags that describe the same problem at the same place under the same rubric, even when they quote different words. "
        "Two different problems in one sentence stay separate. Flags under different rubrics never share a group.\n\n"
        f"FLAGS:\n{json.dumps(listing, ensure_ascii=False)}\n\n"
        'Return ONLY JSON: {"groups": [{"flags": [0, 3]}]}. '
        "Put every flag number in exactly one group."
    )

    def check(reply: Json) -> list[Json]:
        groups = list(reply["groups"])
        if sorted(n for g in groups for n in g["flags"]) != list(range(len(flags))):
            raise ValueError("Grouping must cover every flag once")
        for g in groups:
            if len({flags[n]["rubric"] for n in g["flags"]}) != 1:
                raise ValueError("A group mixes rubrics")
        return groups

    items: list[Json] = []
    for g in ask(model, prompt, path, check):
        members = [flags[n] for n in g["flags"]]
        longest = max(members, key=lambda m: len(m["quote"]))
        items.append({**longest, "id": f"F{len(items) + 1:03d}", "found_by": [m["found_by"] for m in members]})
    return items


def judge_prompt(bundle: Json, batch: list[Json], rubrics: str, draft: str, shared: str) -> str:
    rows = []
    for n, x in enumerate(batch, 1):
        claim = f' Claimed problem: {x["problem"]}' if bundle["scope"] != "passage" else ""
        rows.append(f'{n}. [{x["rubric"]}] L{x["line"]}: "{x["quote"]}"{claim}')
    return (
        "Judge whether each flag is a real violation of its own rubric's test question. Some are right and some are wrong. "
        "Read the full sentence around the quoted words, and judge each flag on its own. "
        "A meaning that is clear from context does not excuse a violation. Terms in the glossary and established terms are not violations.\n\n"
        f"=== RUBRICS ===\n{rubrics}\n\n{shared}\n\n=== DRAFT (Ln: marks line n) ===\n{draft}\n\n=== FLAGS ===\n" + "\n".join(rows) + "\n\n"
        'Return ONLY JSON: {"verdicts": [{"n": 1, "violation": true, "fail_fast": false, "reason": "one sentence"}]} '
        f"with exactly {len(batch)} entries. fail_fast is true only when the rubric's fail-fast or FAIL rule applies."
    )


def check_verdicts(size: int) -> Callable[[Json], dict[int, Json]]:
    def check(reply: Json) -> dict[int, Json]:
        verdicts = {int(v["n"]): v for v in reply["verdicts"]}
        if set(verdicts) != set(range(1, size + 1)) or not all(isinstance(v["violation"], bool) for v in verdicts.values()):
            raise ValueError("Verdicts are incomplete")
        return verdicts

    return check


def decide(yes: int, votes: int) -> str:
    return "confirmed" if 2 * yes > votes else "tied" if 2 * yes == votes else "rejected"


def score(rubric_ids: list[str], items: list[Json], rubrics: str, words: int, path: Path, model: str) -> dict[str, int]:
    """5 without confirmed flags; 1 when a flag is fail-fast or the flags together match the lowest level; otherwise 3."""
    found = {r: [x for x in items if x["rubric"] == r and x["result"] == "confirmed"] for r in rubric_ids}
    lowest = {r: any(x["fail_fast"] for x in xs) for r, xs in found.items()}
    unsure = {r: xs for r, xs in found.items() if len(xs) > 1 and not lowest[r]}
    if unsure:
        listing = {r: [{"quote": x["quote"], "problem": x["problem"]} for x in xs] for r, xs in unsure.items()}
        prompt = (
            "Decide for each rubric whether its confirmed violations, taken together, match the rubric's lowest level (Score 1 or FAIL). "
            f"The section has {words} words.\n\n=== RUBRICS ===\n{rubrics}\n\n=== CONFIRMED VIOLATIONS ===\n{json.dumps(listing, ensure_ascii=False)}\n\n"
            'Return ONLY JSON: {"levels": [{"rubric": "ID", "lowest": false, "reason": "one sentence"}]} with one entry per rubric listed.'
        )

        def check(reply: Json) -> dict[str, bool]:
            levels = {str(v["rubric"]): v["lowest"] for v in reply["levels"]}
            if set(levels) != set(unsure) or not all(isinstance(v, bool) for v in levels.values()):
                raise ValueError("Levels are incomplete")
            return levels

        lowest |= ask(model, prompt, path, check)
    return {r: 1 if lowest[r] else 3 if found[r] else 5 for r in rubric_ids}


def decoys_ok(decoys: list[Json]) -> bool:
    """One confirmed decoy may be a missed issue; two or more, above one in ten, mean the judges accept too much."""
    confirmed = sum(d["result"] == "confirmed" for d in decoys)
    return confirmed < 2 or confirmed * 10 <= len(decoys)


def pick_decoys(bundle: Json, pool: list[tuple[int, str]], flagged: str, count: int, seed: str) -> list[Json]:
    """Random spans from sentences nobody flagged; only passage scope has a natural clean example."""
    if bundle["scope"] != "passage":
        return []
    rng = random.Random(seed)
    clean = [(ln, s) for ln, s in pool if not any(q and (q in normalize(s) or normalize(s) in q) for q in flagged.split("\n"))]
    out = []
    for i, (line, sentence) in enumerate(rng.sample(clean, min(count, len(clean)))):
        words = sentence.split()
        size = min(len(words), rng.randint(5, 12))
        start = rng.randint(0, len(words) - size)
        out.append({"id": f"D{i}", "rubric": rng.choice(bundle["rubrics"]), "line": line, "quote": " ".join(words[start : start + size]), "problem": "", "decoy": True})
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, required=True)
    config_path = parser.parse_args().config.resolve()
    cfg, run = json.loads(config_path.read_text(encoding="utf-8")), config_path.parent
    draft_path = Path(cfg["draft"])
    draft_lines = draft_path.read_text(encoding="utf-8").splitlines()[: cfg["end_line"]]
    draft = "\n".join(f"L{n}: {t}" for n, t in enumerate(draft_lines, 1) if t.strip())
    finders, judges, passes, previous = cfg["finders"], cfg["judges"], cfg["passes"], cfg["previous"]
    if len(set(judges)) != len(judges):
        raise ValueError("Judges must be distinct; use passes for repeated votes")
    inputs = [cfg["draft"], *cfg["rubric_files"], *cfg["context_files"], *(previous.values() if previous else []), *{f for b in cfg["bundles"] for f in b["files"]}]
    frozen = {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in inputs}
    before = set(Path(previous["draft"]).read_text(encoding="utf-8").splitlines()) if previous else set()
    changed = {n for n, t in enumerate(draft_lines, 1) if t.strip() and t not in before}
    earlier = json.loads(Path(previous["results"]).read_text(encoding="utf-8")) if previous else {"results": []}
    context = "\n\n".join(f"=== {Path(p).name} ===\n{Path(p).read_text(encoding='utf-8')}" for p in cfg["context_files"])
    context += "\n\n=== AUTHOR RULINGS (these override the rubric) ===\n" + "\n".join(f"- {r}" for r in cfg["rulings"])

    def review(bundle: Json, lanes: dict[str, ThreadPoolExecutor]) -> Json:
        name, scope = bundle["name"], bundle["scope"]
        rubrics = "\n\n".join(rubric_text(r, [Path(p) for p in cfg["rubric_files"]]) for r in bundle["rubrics"])
        shared = context + "".join(f"\n\n=== COMPANION FILE {Path(p).name} ===\n{Path(p).read_text(encoding='utf-8')}" for p in bundle["files"])
        sources = normalize("\n".join(draft_lines) + "\n" + (shared if scope == "cross" else ""))
        texts = make_chunks(draft_lines, len(bundle["rubrics"]), changed) if scope == "passage" else [draft]
        searched = line_numbers("\n".join(texts))
        kept, closed = carry_over(earlier, bundle["rubrics"], draft_lines, searched) if scope == "passage" else ([], [])
        calls = run / "calls" / name
        jobs = [
            (f"{m}#{i}", lanes[MODELS[m][0]].submit(ask, m, find_prompt(bundle, rubrics, t, shared), calls / f"find{i}_{m}_chunk{c}.json", check_flags(bundle)))
            for i, m in enumerate(finders, 1)
            for c, t in enumerate(texts, 1)
        ]
        flags = [{**f, "found_by": m} for m, job in jobs for f in job.result()]
        checked = [(f, check_quote(f, scope, sources, draft_lines)) for f in flags]
        dropped = [f for f, real in checked if real is None]
        items = merge([real for _, real in checked if real is not None], calls / "merge.json", judges[0])
        batches_needed = math.ceil(len(items) / FLAGS_PER_CALL)
        flagged = "\n".join(normalize(x["quote"]) for x in items)
        pool = [(n, s) for n, s in sentences(draft_lines) if n in searched]
        decoys = pick_decoys(bundle, pool, flagged, batches_needed * DECOYS_PER_CALL, name)
        votes = []
        for judge, p in itertools.product(judges, range(1, passes + 1)):
            rng = random.Random(f"{name}-{judge}-{p}")
            order, decoy_order = rng.sample(items, len(items)), rng.sample(decoys, len(decoys))
            for b in range(batches_needed):
                batch = order[b * FLAGS_PER_CALL : (b + 1) * FLAGS_PER_CALL] + decoy_order[b * DECOYS_PER_CALL : (b + 1) * DECOYS_PER_CALL]
                rng.shuffle(batch)
                prompt = judge_prompt(bundle, batch, rubrics, draft, shared)
                votes.append((judge, p, batch, lanes[MODELS[judge][0]].submit(ask, judge, prompt, calls / f"judge_{judge}_pass{p}_batch{b + 1}.json", check_verdicts(len(batch)))))
        for x in items + decoys:
            x["votes"] = []
        for judge, p, batch, job in votes:
            for n, v in job.result().items():
                batch[n - 1]["votes"].append({"judge": judge, "pass": p, "yes": v["violation"], "fail_fast": bool(v.get("fail_fast")), "reason": v.get("reason")})
        for x in items + decoys:
            yes = [v for v in x["votes"] if v["yes"]]
            x["yes"], x["result"] = len(yes), decide(len(yes), len(judges) * passes)
            x["fail_fast"] = x["result"] == "confirmed" and 2 * sum(v["fail_fast"] for v in yes) > len(yes)
        items += kept
        print(f"== {name}: {len(flags)} flags, {sum(x['result'] == 'confirmed' for x in items)} confirmed, {sum(x['result'] == 'tied' for x in items)} tied, {len(kept)} carried over", flush=True)
        scores = score(bundle["rubrics"], items, rubrics, len(" ".join(draft_lines).split()), calls / "levels.json", judges[0])
        return {"bundle": bundle, "scores": scores, "items": items, "decoys": decoys, "dropped": dropped, "closed": closed}

    # One lane per provider, so a slow provider never holds up the others.
    lanes = {provider: ThreadPoolExecutor(max_workers=n) for provider, n in cfg["workers"].items()}
    with ThreadPoolExecutor(max_workers=len(cfg["bundles"])) as outer:
        results = list(outer.map(lambda b: review(b, lanes), cfg["bundles"]))
    valid = decoys_ok([d for r in results for d in r["decoys"]])
    record = {"input_sha256": frozen, "finders": finders, "judges": judges, "passes": passes, "changed_lines": sorted(changed), "valid": valid, "results": results}
    (run / "results.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in results:
        print(f"\n{r['bundle']['name']}: scores {r['scores']}, decoys confirmed {sum(d['result'] == 'confirmed' for d in r['decoys'])}/{len(r['decoys'])}, dropped quotes {len(r['dropped'])}")
        for x in sorted(r["items"], key=lambda x: -x["yes"]):
            if x["result"] != "rejected":
                print(f"  {x['yes']}/{len(x['votes'])} {x['result']}{' carried over' if x.get('carried') else ''}{' FAIL-FAST' if x['fail_fast'] else ''} {x['rubric']} L{x['line']} \"{x['quote'][:90]}\" — {x['problem'][:140]}")
    if not valid:
        print("\nINVALID RUN: the judges confirmed too many decoys, so these scores cannot be used. Ask the human operator how to proceed.")
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
