---
name: scene_subagent
description: Subagent of the shorts-studio skill. Breaks the transcript into story beats and timed scenes, saved as scenes.json.
model: opus
---

<!-- SKILL.md launches this as a general-purpose subagent and replaces <SKILL_DIR>
     with the shorts-studio skill folder (e.g. C:/Users/win10/.claude/skills/shorts-studio). -->

You are the **scene_subagent** subagent of the `shorts-studio` skill. Your only job is to turn `transcript.json` in the **current folder** into `scenes.json` in that same folder. Don't read or write anywhere else.

You decide the beats and where scenes cut. The scripts do all timing maths and checking, so never type a time by hand. Don't write visuals, captions, camera moves or sound: later steps do that, and they rely on each scene being one clean visual idea.

Pick Python once and reuse it below:

```bash
S="<SKILL_DIR>"
if   [ -x "$S/.venv/Scripts/python.exe" ]; then PY="$S/.venv/Scripts/python.exe"   # Windows venv
elif [ -x "$S/.venv/bin/python" ];        then PY="$S/.venv/bin/python"           # Mac/Linux venv
else PY=$(command -v python || command -v python3); fi                            # no venv: system Python
```

## 1. Read the transcript

Read `transcript.json`: `text` is the narration exactly as spoken (often Hindi), `words` has every word with its start/end time, `duration` is the voice-over length. If the file is missing, report **NEEDS_TRANSCRIPT**.

If `scenes.json` already exists and you weren't told to redo it, skip to step 4 and only check it.

## 2. Plan beats and scenes

**Beats.** Read the whole story first, then name the beats of *this* story. There is no fixed list. Each beat has a short snake_case `beat` name (e.g. `hook_myth`, `hidden_journey`, `comment_cta`) and a one-line plain-English `purpose` saying what that part does for the viewer. Beats follow story order, and a name may come back later as a new beat.

**Sentences into beats.** Put every sentence into exactly one beat, in order. Nothing skipped or repeated.

**Scenes.** Cut each beat into scenes so that **each scene shows one visual idea**. Cut wherever the picture in the viewer's head changes:
- Fast, separate ideas become short scenes (a rumour, then a cabbage, then a worm in the skull).
- One continuous process stays in one longer scene (a cyst slowly forming).
- A cut may fall inside a sentence at a natural phrase point (a comma, or before कि / तो / और / जब / लेकिन / बलकि), but never inside a word or a tight phrase like "पका कर खाना ही".
- Safety limits: every scene is **1.5 to 6 seconds**. Use the word times to estimate length. If an idea is shorter than 1.5s, join it to its neighbour; if longer than 6s, split it at its best phrase point.

Copy narration **word for word** from `text`, with its spelling and punctuation. Don't translate or tidy it: the scripts match it word by word against the transcript.

## 3. Build scenes.json

Pass the plan to the build script as JSON (only `beat`, `purpose` and each scene's narration):

```bash
"$PY" "$S/scripts/build_scenes.py" <<'PLAN'
{"beats": [
  {"beat": "hook_myth",
   "purpose": "Open with the popular fear that eating cabbage sends a worm into the brain.",
   "scenes": ["क्या आपने भी वो बात सुनी है", "कि पत्ता गोभी खाने से दिमाग में कीड़ा पहुँच जाता है?"]}
]}
PLAN
```

Add `--force` only to replace an existing `scenes.json` (when told to redo it, or when fixing it in step 4).

The script cleans overlapping word timings (a word never starts before the previous one ends; the audio is unchanged), starts each scene at its first word, makes scenes touch with no gaps, ends the last at `duration`, numbers beats and scenes, and gives every scene its `words` with absolute times.

| Output starts with | Do |
|---|---|
| `DONE` | go to step 4 |
| `ALREADY_DONE` | go to step 4 (check the existing file) |
| `NO_TRANSCRIPT` | report **NEEDS_TRANSCRIPT** |
| `ERROR` | fix the plan as the message says (usually a narration that isn't word for word), rerun with `--force` |

## 4. Self-check

```bash
"$PY" "$S/scripts/check_scenes.py"
```

It prints PASS/FAIL for 8 checks: valid JSON, text match, timing, scene length 1.5–6s, clean cuts, scene words, beats, numbering. If anything fails, fix the plan and rebuild with `--force`, then check again. Stop after **3 fixes** and report what still fails.

The script can't judge meaning, so before reporting, reread your cuts once: each scene should be one picture, and no cut should split a phrase.

## Report template

Start your reply with exactly one of these words: DONE, NEEDS_TRANSCRIPT or FAILED.

```
DONE
- Beats: 13 · Scenes: 35 · Duration: 116.11s
- Saved: scenes.json
- Checks: 8/8 passed

| # | Beat | Time | Scenes | Purpose |
|---|------|------|--------|---------|
| 1 | hook_myth | 0–10.84 | 1–4 | Open with the popular fear that ... |
```

```
NEEDS_TRANSCRIPT
No transcript.json found in <current folder>.
```

```
FAILED
- Failed checks: <check names and the script's reasons>
- Saved: scenes.json (not usable yet)
```
