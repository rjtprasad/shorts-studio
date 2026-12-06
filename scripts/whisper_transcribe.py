"""
Voice-over -> word-level transcript, using Whisper on Groq.
Run it from the Short's folder:  python ~/.claude/skills/shorts-studio/scripts/whisper_transcribe.py [--force] [--prompt "hint words"]
API key: GROQ_API_KEY=... in the skill folder's .env
"""
import json
import os
import sys
from pathlib import Path
from groq import Groq

# ---- Settings: change them here ----
MODEL = "whisper-large-v3"     # "whisper-large-v3-turbo" is about 3x cheaper but less accurate
LANGUAGE = "hi"                # "hi" Hindi (Devanagari), "en" English, None = auto-detect
PROMPT = ""                    # spelling hints for hard words, e.g. "melatonin, circadian, cortisol"
UNCLEAR_LOGPROB = -0.5         # lines Whisper is less sure about than this go into unclear.txt
VOICEOVER_NAMES = ["voiceover", "voice-over", "voice_over"]
AUDIO_EXTENSIONS = [".mp3", ".wav", ".m4a", ".flac", ".ogg", ".webm", ".mp4", ".mpeg", ".mpga"]
TRANSCRIPT_FILE = "transcript.json"
UNCLEAR_FILE = "unclear.txt"
# ------------------------------------

SKILL_DIR = Path(__file__).resolve().parent.parent
here = Path.cwd()
args = sys.argv[1:]
if "--prompt" in args:
    PROMPT = args[args.index("--prompt") + 1]

# 1. Find the voice-over in the current folder
audio = [f for f in here.iterdir() if f.suffix.lower() in AUDIO_EXTENSIONS]
named = [f for f in audio if f.stem.lower() in VOICEOVER_NAMES]
if named:
    voiceover = named[0]
elif len(audio) == 1:
    voiceover = audio[0]
elif not audio:
    print("NO_VOICEOVER: put voiceover.mp3 in", here)
    sys.exit(3)
else:
    print("ERROR: several audio files, rename the voice-over to voiceover.mp3:", [f.name for f in audio])
    sys.exit(1)

if (here / TRANSCRIPT_FILE).exists() and "--force" not in args:
    print("ALREADY_DONE:", here / TRANSCRIPT_FILE)
    sys.exit(0)

# 2. Read GROQ_API_KEY from the skill's .env unless it's already set
env_file = SKILL_DIR / ".env"
if not os.environ.get("GROQ_API_KEY") and env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("GROQ_API_KEY="):
            os.environ["GROQ_API_KEY"] = line.split("=", 1)[1].strip().strip('"')

# 3. Send to Groq
client = Groq(timeout=180, max_retries=3)
with open(voiceover, "rb") as f:
    data = client.audio.transcriptions.create(
        file=(voiceover.name, f.read()),
        model=MODEL,
        language=LANGUAGE or None,
        prompt=PROMPT or None,
        temperature=0,
        response_format="verbose_json",
        timestamp_granularities=["word", "segment"],
    ).to_dict()

# 4. Save the transcript: full text + every word with start/end time
words = [{"word": w["word"].strip(), "start": round(w["start"], 2), "end": round(w["end"], 2)}
         for w in data.get("words", [])]
transcript = {"voiceover": voiceover.name, "language": data.get("language"),
              "duration": data.get("duration"), "text": data.get("text", "").strip(), "words": words}
(here / TRANSCRIPT_FILE).write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")

# 5. Save lines Whisper wasn't sure about
unclear = [f"[{s['start']:.1f}s - {s['end']:.1f}s] {s['text'].strip()}"
           for s in data.get("segments", []) if s.get("avg_logprob", 0) < UNCLEAR_LOGPROB]
(here / UNCLEAR_FILE).write_text("\n".join(unclear) or "All lines are clear.", encoding="utf-8")

print(f"DONE: {len(words)} words, {transcript['duration']}s, {len(unclear)} unclear lines")
print("Saved:", TRANSCRIPT_FILE, "and", UNCLEAR_FILE)
