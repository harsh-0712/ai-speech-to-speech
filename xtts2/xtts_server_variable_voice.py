from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import Response, PlainTextResponse
from typing import Annotated
from TTS.api import TTS
import tempfile, os, subprocess
import soundfile as sf
import numpy as np

app = FastAPI(title="Coqui XTTS v2 Server")
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")

def to_wav_22k_mono(src_path: str) -> str:
    out_path = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", src_path, "-ar", "22050", "-ac", "1", out_path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg failed converting reference voice to wav")
    return out_path

@app.get("/health", response_class=PlainTextResponse)
def health(): return "ok"

@app.post("/clone-tts")
async def clone_tts(
    text: Annotated[str, Form()],
    voice: Annotated[UploadFile, File(...)],
    language: Annotated[str, Form()] = "en"
):
    # save upload
    suffix = os.path.splitext(voice.filename or "")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as vf:
        vf.write(await voice.read())
        raw_voice_path = vf.name

    # normalize input voice
    voice_path = to_wav_22k_mono(raw_voice_path)

    # synthesize
    wav = tts.tts(text=text, speaker_wav=voice_path, language=language)
    audio = np.asarray(wav, dtype=np.float32)

    # write PCM16 WAV explicitly
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as out:
        sf.write(out.name, audio, 22050, format="WAV", subtype="PCM_16")
        audio_bytes = open(out.name, "rb").read()

    # cleanup
    for p in (raw_voice_path, voice_path, out.name):
        try: os.unlink(p)
        except: pass

    return Response(content=audio_bytes, media_type="audio/wav")
