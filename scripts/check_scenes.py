#!/usr/bin/env python3
"""Self-check for scenes.json, made by scene_subagent.

Run inside the Short's folder (reads transcript.json and scenes.json there),
or pass both files:  python check_scenes.py [transcript.json scenes.json]

Prints PASS or FAIL for each of 8 checks with the reasons, then a last line
RESULT: PASSED or RESULT: FAILED. Exit code 0 = all passed, 1 = failed.
Python 3, standard library only.
"""
import json
import sys

# ---- Settings ----
TRANSCRIPT_FILE = "transcript.json"
SCENES_FILE = "scenes.json"
MIN_LEN, MAX_LEN = 1.5, 6.0     # safety limits for one scene, in seconds
TOL = 0.011                     # times are rounded to 2 decimals
# ------------------

NAMES = {
    1: "Valid JSON and fields",
    2: "Text match",
    3: "Timing: starts at 0, ends at duration, no gaps or overlaps",
    4: f"Scene length {MIN_LEN:g}-{MAX_LEN:g}s and length = end - start",
    5: "Clean cuts on word boundaries",
    6: "Scene words: match narration, inside scene, in order",
    7: "Beats: name, purpose, scenes, start/end, order",
    8: "Numbering and totals",
}


def norm(s):
    return " ".join(str(s).split())


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def clean_words(words):
    """Same cleaning as build_scenes.py: 2 decimals, no word starts before
    the previous word ends."""
    out, prev_end = [], 0.0
    for w in words:
        start = max(round(float(w["start"]), 2), prev_end)
        end = max(round(float(w["end"]), 2), start)
        out.append({"word": w["word"], "start": start, "end": end})
        prev_end = end
    return out


def check_fields(d):
    e = []
    if not isinstance(d, dict):
        return ["top level is not an object"]
    for k, ok in [("full_text", lambda v: isinstance(v, str)), ("duration", num),
                  ("total_beats", lambda v: isinstance(v, int)),
                  ("total_scenes", lambda v: isinstance(v, int)),
                  ("beats", lambda v: isinstance(v, list))]:
        if k not in d:
            e.append(f"missing '{k}'")
        elif not ok(d[k]):
            e.append(f"'{k}' has the wrong type")
    for bi, b in enumerate(d.get("beats") if isinstance(d.get("beats"), list) else []):
        where = f"beats[{bi}]"
        if not isinstance(b, dict):
            e.append(f"{where} is not an object")
            continue
        for k in ("id", "beat", "purpose", "start", "end", "scenes"):
            if k not in b:
                e.append(f"{where} missing '{k}'")
        for si, s in enumerate(b.get("scenes") if isinstance(b.get("scenes"), list) else []):
            w = f"{where}.scenes[{si}]"
            if not isinstance(s, dict):
                e.append(f"{w} is not an object")
                continue
            for k in ("scene", "start", "end", "length", "narration", "words"):
                if k not in s:
                    e.append(f"{w} missing '{k}'")
            for k in ("start", "end", "length"):
                if k in s and not num(s[k]):
                    e.append(f"{w}.{k} must be a number")
            if not isinstance(s.get("words", []), list):
                e.append(f"{w}.words must be a list")
                continue
            for wi, x in enumerate(s.get("words", [])):
                if not (isinstance(x, dict) and isinstance(x.get("word"), str)
                        and num(x.get("start")) and num(x.get("end"))):
                    e.append(f"{w}.words[{wi}] needs word, start and end")
    return e


def run(tpath, spath):
    res = {}
    with open(tpath, encoding="utf-8") as f:
        tr = json.load(f)
    try:
        with open(spath, encoding="utf-8") as f:
            d = json.load(f)
        res[1] = check_fields(d)
    except FileNotFoundError:
        res[1] = [f"{spath} not found"]
    except json.JSONDecodeError as ex:
        res[1] = [f"not valid JSON: {ex}"]
    if res[1]:
        return res

    beats = d["beats"]
    scenes = [s for b in beats for s in b["scenes"]]
    duration = round(float(tr["duration"]), 2)
    tw = clean_words(tr["words"])
    text = norm(tr["text"])

    # 2. Text match
    e = []
    if norm(d["full_text"]) != text:
        e.append("full_text is not the transcript text")
    joined = norm(" ".join(s["narration"] for s in scenes)).split()
    want = text.split()
    if joined != want:
        k = next((i for i, (a, b) in enumerate(zip(joined, want)) if a != b), min(len(joined), len(want)))
        e.append(f"narrations differ from the transcript at word #{k + 1}: "
                 f"got '{' '.join(joined[k:k + 4])}', expected '{' '.join(want[k:k + 4])}'")
    for s in scenes:
        if not norm(s["narration"]):
            e.append(f"scene {s['scene']} has no narration")
    res[2] = e

    # 3. Timing
    e = []
    if abs(d["duration"] - duration) > TOL:
        e.append(f"duration is {d['duration']}, transcript says {duration}")
    if scenes and abs(scenes[0]["start"]) > TOL:
        e.append(f"scene 1 starts at {scenes[0]['start']}, must be 0")
    if scenes and abs(scenes[-1]["end"] - duration) > TOL:
        e.append(f"last scene ends at {scenes[-1]['end']}, must be {duration}")
    for p, n in zip(scenes, scenes[1:]):
        gap = round(n["start"] - p["end"], 2)
        if abs(gap) > TOL:
            e.append(f"{'gap' if gap > 0 else 'overlap'} of {abs(gap)}s between scene {p['scene']} and {n['scene']}")
    res[3] = e

    # 4. Length
    e = []
    for s in scenes:
        real = round(s["end"] - s["start"], 2)
        if abs(s["length"] - real) > TOL:
            e.append(f"scene {s['scene']}: length {s['length']} but end - start = {real}")
        if real < MIN_LEN - TOL or real > MAX_LEN + TOL:
            e.append(f"scene {s['scene']} is {real}s (allowed {MIN_LEN:g}-{MAX_LEN:g}s)")
    res[4] = e

    # 5. Clean cuts: each scene starts exactly at its first word (cleaned time)
    e = []
    if res[2]:
        e.append("skipped until text match passes")
    else:
        pos = 0
        for i, s in enumerate(scenes):
            first = tw[pos]
            want_t = 0.0 if i == 0 else first["start"]
            if abs(s["start"] - want_t) > TOL:
                e.append(f"scene {s['scene']} starts at {s['start']}s, but its first word "
                         f"'{first['word']}' starts at {want_t}s")
            pos += len(s["narration"].split())
    res[5] = e

    # 6. Scene words
    e = []
    allw = []
    for s in scenes:
        ws = s["words"]
        if norm(" ".join(w["word"] for w in ws)) != norm(s["narration"]):
            e.append(f"scene {s['scene']}: words joined do not equal its narration")
        for w in ws:
            if w["start"] < s["start"] - TOL or w["end"] > s["end"] + TOL:
                e.append(f"scene {s['scene']}: '{w['word']}' ({w['start']}-{w['end']}) is outside the scene")
            if w["end"] < w["start"] - TOL:
                e.append(f"scene {s['scene']}: '{w['word']}' ends before it starts")
        allw += ws
    for p, n in zip(allw, allw[1:]):
        if n["start"] < p["end"] - TOL:
            e.append(f"'{n['word']}' starts at {n['start']} before '{p['word']}' ends at {p['end']}")
    if len(allw) == len(tw):
        for a, b in zip(allw, tw):
            if a["word"] != b["word"] or abs(a["start"] - b["start"]) > TOL or abs(a["end"] - b["end"]) > TOL:
                e.append(f"'{a['word']}' {a['start']}-{a['end']} does not match the cleaned "
                         f"transcript '{b['word']}' {b['start']}-{b['end']}")
                break
    else:
        e.append(f"scenes hold {len(allw)} words, transcript has {len(tw)}")
    res[6] = e

    # 7. Beats
    e = []
    for b in beats:
        lbl = f"beat {b['id']}"
        if not norm(b["beat"]):
            e.append(f"{lbl} has no name")
        if not norm(b["purpose"]):
            e.append(f"{lbl} has no purpose")
        if not b["scenes"]:
            e.append(f"{lbl} has no scenes")
            continue
        if abs(b["start"] - b["scenes"][0]["start"]) > TOL:
            e.append(f"{lbl} start {b['start']} is not its first scene's start {b['scenes'][0]['start']}")
        if abs(b["end"] - b["scenes"][-1]["end"]) > TOL:
            e.append(f"{lbl} end {b['end']} is not its last scene's end {b['scenes'][-1]['end']}")
    for p, n in zip(beats, beats[1:]):
        if abs(n["start"] - p["end"]) > TOL:
            e.append(f"beat {n['id']} starts at {n['start']}, beat {p['id']} ends at {p['end']}")
    res[7] = e

    # 8. Numbering and totals
    e = []
    for i, b in enumerate(beats, 1):
        if b["id"] != i:
            e.append(f"beat #{i} has id {b['id']}")
    for i, s in enumerate(scenes, 1):
        if s["scene"] != i:
            e.append(f"scene #{i} is numbered {s['scene']}")
    if d["total_beats"] != len(beats):
        e.append(f"total_beats is {d['total_beats']}, real count {len(beats)}")
    if d["total_scenes"] != len(scenes):
        e.append(f"total_scenes is {d['total_scenes']}, real count {len(scenes)}")
    res[8] = e
    return res


def main():
    args = sys.argv[1:]
    tpath, spath = (args + [None, None])[:2] if len(args) == 2 else (TRANSCRIPT_FILE, SCENES_FILE)
    res = run(tpath, spath)
    ok = True
    for k, name in NAMES.items():
        if k not in res:
            print(f"[SKIP] {k}. {name} (fix check 1 first)")
            ok = False
            continue
        errs = res[k]
        ok = ok and not errs
        print(f"[{'FAIL' if errs else 'PASS'}] {k}. {name}")
        for m in errs[:8]:
            print(f"       - {m}")
        if len(errs) > 8:
            print(f"       - ... {len(errs) - 8} more")
    print("RESULT: PASSED" if ok else "RESULT: FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
