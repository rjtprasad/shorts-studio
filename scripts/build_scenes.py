#!/usr/bin/env python3
"""Build scenes.json from a scene plan, with all timings worked out.

Run inside the Short's folder (it needs transcript.json there). The plan is
read from stdin as JSON:

    {"beats": [
        {"beat": "hook_myth",
         "purpose": "One line on what this beat does for the viewer.",
         "scenes": ["narration of scene 1", "narration of scene 2"]}
    ]}

Narrations must be copied word for word from the transcript, in order.
The script matches them to transcript words and fills in every time.

Usage:  python build_scenes.py [--force] < plan.json
Output: first word DONE, ALREADY_DONE, NO_TRANSCRIPT or ERROR.
Python 3, standard library only.
"""
import json
import os
import sys

# ---- Settings ----
TRANSCRIPT_FILE = "transcript.json"
SCENES_FILE = "scenes.json"
# ------------------


def clean_words(words):
    """Round to 2 decimals and remove overlaps: a word never starts before
    the previous word ends. The audio is unchanged; only the numbers are."""
    out, prev_end = [], 0.0
    for w in words:
        start = max(round(float(w["start"]), 2), prev_end)
        end = max(round(float(w["end"]), 2), start)
        out.append({"word": w["word"], "start": start, "end": end})
        prev_end = end
    return out


def main():
    force = "--force" in sys.argv[1:]
    if not os.path.exists(TRANSCRIPT_FILE):
        print(f"NO_TRANSCRIPT {TRANSCRIPT_FILE} not found in {os.getcwd()}")
        return
    if os.path.exists(SCENES_FILE) and not force:
        print(f"ALREADY_DONE {SCENES_FILE} already exists (use --force to rebuild)")
        return

    try:
        plan = json.loads(sys.stdin.read())
    except json.JSONDecodeError as e:
        print(f"ERROR plan is not valid JSON: {e}")
        sys.exit(1)

    with open(TRANSCRIPT_FILE, encoding="utf-8") as f:
        tr = json.load(f)
    words = clean_words(tr["words"])
    duration = round(float(tr["duration"]), 2)

    if [w["word"] for w in words] != tr["text"].split():
        print("ERROR transcript words[] do not match its text; re-run the transcriber")
        sys.exit(1)

    # Match each narration to the next run of transcript words.
    flat, pos = [], 0
    for b in plan.get("beats", []):
        for narration in b.get("scenes", []):
            toks = narration.split()
            got = [w["word"] for w in words[pos:pos + len(toks)]]
            if not toks or toks != got:
                k = next((i for i, (a, c) in enumerate(zip(toks, got)) if a != c), min(len(toks), len(got)))
                exp = " ".join(w["word"] for w in words[pos + k:pos + k + 4])
                print(f"ERROR narration does not match the transcript at word #{pos + k + 1}: "
                      f"plan has '{' '.join(toks[k:k + 4])}', transcript has '{exp}'")
                sys.exit(1)
            flat.append((b, narration.strip(), words[pos:pos + len(toks)]))
            pos += len(toks)
    if pos != len(words):
        print(f"ERROR plan stops at word #{pos} of {len(words)}; every word must be in a scene")
        sys.exit(1)

    beats, n = [], 0
    for i, (b, narration, ws) in enumerate(flat):
        start = 0.0 if i == 0 else ws[0]["start"]
        end = duration if i == len(flat) - 1 else flat[i + 1][2][0]["start"]
        n += 1
        scene = {"scene": n, "start": start, "end": end, "length": round(end - start, 2),
                 "narration": narration, "words": ws}
        if not beats or beats[-1]["_src"] is not b:
            beats.append({"_src": b, "id": len(beats) + 1, "beat": b.get("beat", ""),
                          "purpose": b.get("purpose", ""), "start": start, "end": end, "scenes": []})
        beats[-1]["scenes"].append(scene)
        beats[-1]["end"] = end
    for b in beats:
        del b["_src"]

    out = {"full_text": tr["text"], "duration": duration, "total_beats": len(beats),
           "total_scenes": n, "beats": beats}
    with open(SCENES_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"DONE {SCENES_FILE}: {len(beats)} beats, {n} scenes, {duration}s")


if __name__ == "__main__":
    main()
