from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import Response, PlainTextResponse
from TTS.api import TTS
import tempfile, os
import soundfile as sf
import numpy as np


app = FastAPI(title="Coqui XTTS v2 Server")

# Loads model once (first run downloads weights)
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

@app.get("/health", response_class=PlainTextResponse)
def health():
    return "ok"

@app.post("/clone-tts")
async def clone_tts(
    text: str = Form(...),
    voice: UploadFile = File(...),      # short reference (2–10s) wav/mp3/m4a
    language: str = Form("en")
):
    # Save reference to temp file
    suffix = os.path.splitext(voice.filename or "")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as vf:
        vf.write(await voice.read())
        voice_path = vf.name

    # Synthesize in cloned voice
    wav = tts.tts(text=text, speaker_wav=voice_path, language=language)

    # Write 22.05 kHz mono WAV and stream back
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as out:
        sf.write(out.name, np.asarray(wav), 22050)
        audio_bytes = open(out.name, "rb").read()

    try:
        os.unlink(voice_path)
        os.unlink(out.name)
    except Exception:
        pass

    return Response(content=audio_bytes, media_type="audio/wav")
