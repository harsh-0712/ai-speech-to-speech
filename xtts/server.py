# xtts_server.py
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import Response, PlainTextResponse
from typing import Annotated

from TTS.api import TTS  # <- use the TTS package name
import tempfile, os
import soundfile as sf
import numpy as np

app = FastAPI(title="Coqui XTTS v2 Server")

# Load once (first run downloads model weights)
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

@app.get("/health", response_class=PlainTextResponse)
def health():
    return "ok"

@app.post("/clone-tts")
async def clone_tts(
    text: Annotated[str, Form()],
    voice: Annotated[UploadFile, File(...)] ,
    language: Annotated[str, Form()] = "en"
):
    # save reference clip
    suffix = os.path.splitext(voice.filename or "")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as vf:
        vf.write(await voice.read())
        voice_path = vf.name

    # synthesize (returns float waveform)
    wav = tts.tts(text=text, speaker_wav=voice_path, language=language)

    # write 22.05k mono wav and return
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as out:
        sf.write(out.name, np.asarray(wav), 22050)
        audio = open(out.name, "rb").read()

    try:
        os.unlink(voice_path)
        os.unlink(out.name)
    except Exception:
        pass

    return Response(content=audio, media_type="audio/wav")
