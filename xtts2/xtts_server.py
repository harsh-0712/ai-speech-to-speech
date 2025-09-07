# fixed_xtts_server.py
from fastapi import FastAPI, Form
from fastapi.responses import Response, PlainTextResponse
from typing import Annotated
from TTS.api import TTS
import os, tempfile, subprocess
import numpy as np
import soundfile as sf

app = FastAPI(title="Coqui XTTS v2 Fixed Voice Server")

# ---- Config: set your reference voice path via env or place fixed_voice.(wav|m4a|mp3) in cwd
FIXED_VOICE_INPUT = '/Users/5108878/Desktop/Work/Personal/VoiceToText/asr/akshayKumar/merged_denoise.wav'  # allow m4a/mp3 too
FIXED_LANGUAGE    = 'en'                 # default language
SAMPLE_RATE       = 22050

def to_wav_22k_mono(src_path: str) -> str:
    out_path = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    proc = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", src_path, "-ar", str(SAMPLE_RATE), "-ac", "1", out_path],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    if proc.returncode != 0:
        try: os.unlink(out_path)
        except: pass
        raise RuntimeError(f"ffmpeg conversion failed:\n{proc.stderr}")
    return out_path

# ---- Load model once
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

# ---- Prepare fixed voice once (convert to clean WAV if needed)
if not os.path.exists(FIXED_VOICE_INPUT):
    raise FileNotFoundError(
        f"Fixed voice file not found at '{FIXED_VOICE_INPUT}'. "
        "Set FIXED_VOICE_PATH or put fixed_voice.wav in the working directory."
    )
FIXED_VOICE_WAV = to_wav_22k_mono(FIXED_VOICE_INPUT)

@app.get("/health", response_class=PlainTextResponse)
def health():
    return "ok"

@app.post("/tts")
async def tts_fixed(
    text: Annotated[str, Form(...)],
    language: Annotated[str, Form()] = FIXED_LANGUAGE
):
    # Synthesize with fixed voice
    wav = tts.tts(text=text, speaker_wav=FIXED_VOICE_WAV, language=language)

    # Ensure PCM16 WAV
    audio = np.asarray(wav, dtype=np.float32)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as out:
        sf.write(out.name, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
        audio_bytes = open(out.name, "rb").read()
        try: os.unlink(out.name)
        except: pass

    return Response(content=audio_bytes, media_type="audio/wav")
