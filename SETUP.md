# Shorts Studio: Setup

Shorts Studio is a Claude Code skill for creating explainer YouTube Shorts.

Current steps: transcription and scene breakdown. More steps will be added.

## Requirements

- Claude Code
- Python 3.10 or newer (`python` on Windows, `python3` on Mac and Linux)
- A Groq API key ([console.groq.com/keys](https://console.groq.com/keys))

## Installation

### 1. Copy the skill folder

Copy the whole `shorts-studio` folder to:

- Windows: `C:\Users\win10\.claude\skills\shorts-studio\`
- Mac and Linux: `~/.claude/skills/shorts-studio/`

### 2. Create the Python environment

The skill uses its own virtual environment (`.venv`) inside the skill folder. Create it once.

Windows (PowerShell):

```powershell
cd C:\Users\win10\.claude\skills\shorts-studio
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Mac and Linux (Terminal):

```bash
cd ~/.claude/skills/shorts-studio
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

On Ubuntu or Debian, if `venv` is missing, install it first with `sudo apt install python3-venv`.

You don't need to activate it, because the subagents find the venv's Python on their own (`.venv\Scripts\python.exe` on Windows, `.venv/bin/python` on Mac and Linux). If `.venv` is missing, they use the system Python, and transcription then fails because `groq` isn't installed there.

### 3. Add your API key

Create a `.env` file in the skill folder with your key:

```
GROQ_API_KEY=gsk_your_key_here
```

**Security**
- Only `whisper_transcribe.py` uses the key. It reads `.env` directly, and the key never passes through Claude.
- Claude and its subagents must never open, read, edit, print or copy `.env`, and must never ask for the key in chat.
- Never paste the key into a chat, commit `.env` to Git, or share the skill folder with `.env` inside.
- If the key is ever exposed, revoke it at [console.groq.com/keys](https://console.groq.com/keys) and create a new one.

### 4. Restart Claude Code

Restart Claude Code to load the skill. Restart it again after you change any skill file.

## Folder structure

```
shorts-studio\
├── SKILL.md                     Main skill: runs the steps in order
├── SETUP.md                     This guide
├── requirements.txt             Python packages
├── .env                         Your API key (you create this)
├── .venv\                       Python environment (you create this)
├── agents\
│   ├── transcriber_subagent.md  Step 1: transcription
│   └── scene_subagent.md        Step 2: scene breakdown
└── scripts\
    ├── whisper_transcribe.py    Groq Whisper transcription
    ├── build_scenes.py          Builds scenes.json from the scene plan
    └── check_scenes.py          Validates scenes.json
```

## Usage

1. Create a folder for the Short and put the voice-over in it as `voiceover.mp3`. WAV and M4A files also work.
2. Open Claude Code in that folder and run `/shorts-studio`, or say "make a short".
3. The skill runs these steps and saves all output in the same folder:

| Step | Output | Contents |
|---|---|---|
| 1. Transcribe | `transcript.json` | Full text and the timing of every word |
| | `unclear.txt` | Lines that Whisper was unsure about, which you review |
| 2. Scene breakdown | `scenes.json` | Story beats and scenes (1.5–6s each, one visual idea per scene) with word timings |

To redo a step, ask for it, for example "redo the transcript" or "redo the scenes".

## Transcription settings

The settings are at the top of `scripts\whisper_transcribe.py`, in the `# ---- Settings ----` section.

| Setting | Default | Description |
|---|---|---|
| `MODEL` | `whisper-large-v3` | `whisper-large-v3` (most accurate) and `whisper-large-v3-turbo` (faster, less accurate). |
| `LANGUAGE` | `"hi"` | `"hi"` for Hindi (Devanagari), `"en"` for English, `None` to auto-detect. |

For other settings, see the script.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'groq'` | The `.venv` folder is missing or incomplete. Repeat Installation step 2. |
| `AuthenticationError` or `api_key` | Check that `.env` exists in the skill folder, is named exactly `.env`, and contains a valid `GROQ_API_KEY`. |
| `several audio files` | Rename the voice-over to `voiceover.mp3`. |
| `RateLimitError` | Wait a minute, then try again. |
| `413` or `too large` | Export the voice-over as MP3. |
| Skill not found or old version running | Restart Claude Code. |
