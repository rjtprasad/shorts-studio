---
name: shorts-studio
description: Generates a faceless YouTube Short (facts about how surroundings affect the human body and life) from the user's voice-over, step by step, using subagents. Use when the user asks to make, generate or continue a Short in the current folder.
---

# Shorts Studio

The **current working directory is the Short's folder**. Every input and output for this Short lives there. Never save files anywhere else.

Each step is a subagent. Run them in order, and start a step only after the previous one reports `DONE`.

## Step 1: Transcribe the voice-over (`transcriber_subagent`)

The skill folder is `${CLAUDE_SKILL_DIR}` (if that wasn't filled in, it's `~/.claude/skills/shorts-studio`). Call it SKILL_DIR below, written as a full path with forward slashes.

1. Read `SKILL_DIR/agents/transcriber_subagent.md`.
2. Launch a subagent with the Agent tool (called Task in older Claude Code versions):
   - `subagent_type`: `general-purpose`
   - `model`: `haiku`
   - `prompt`: the full text of that file after the frontmatter, with every `<SKILL_DIR>` replaced by the real SKILL_DIR path, followed by the line: "Transcribe the voice-over in the current directory: <current working directory>."

Then act on the first word of its reply:
- **DONE**: show the user its summary (words, duration, unclear lines), then go on to Step 2 (after the check below).
- **NEEDS_VOICEOVER**: stop and tell the user:
  > **Please provide the voice-over.** I couldn't find an audio file in this folder.
  > Add it here as `voiceover.mp3` (wav or m4a also work), then ask me to continue.
- **FAILED**: show the error and the fix, then stop.

If the subagent lists lines to check, ask the user whether the wording is right before starting Step 2. If something is wrong, re-run Step 1, telling the subagent to use `--force --prompt "<correct words>"`.

Output of this step: `transcript.json` (text plus every word with its start/end time) and `unclear.txt` (lines to check).

## Step 2: Break the story into scenes (`scene_subagent`)

1. Read `SKILL_DIR/agents/scene_subagent.md`.
2. Launch a subagent with the Agent tool:
   - `subagent_type`: `general-purpose`
   - `model`: `opus`
   - `prompt`: the full text of that file after the frontmatter, with every `<SKILL_DIR>` replaced by the real SKILL_DIR path, followed by the line: "Break the transcript in the current directory into scenes: <current working directory>."

Then act on the first word of its reply:
- **DONE**: show the user its beats table and scene count, and stop.
- **NEEDS_TRANSCRIPT**: run Step 1 first, then Step 2 again.
- **FAILED**: show the failed checks, then stop.

To redo the scenes, re-run Step 2 and tell the subagent to rebuild with `--force`.

Output of this step: `scenes.json` (beats, each with its scenes; every scene has its time range, narration and word timings).

## Files in this skill

- `agents/transcriber_subagent.md`: instructions for the Step 1 subagent.
- `agents/scene_subagent.md`: instructions for the Step 2 subagent.
- `requirements.txt`: Python packages (`groq`). They're installed into the skill's own `.venv`, which the subagent uses automatically.
- `scripts/whisper_transcribe.py`: the Groq Whisper call that `transcriber_subagent` runs. Its settings (model, language, file names) are at the top of the file.
- `scripts/build_scenes.py`: turns the scene plan from `scene_subagent` into `scenes.json`, with all timings worked out.
- `scripts/check_scenes.py`: the 8 self-checks `scene_subagent` runs on `scenes.json`. Scene length limits are at the top of the file.
- `.env`: holds API keys with a service prefix (`GROQ_API_KEY`, ...). Created by the user and never shared.
