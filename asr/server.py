from fastapi import FastAPI, UploadFile, File
from fastapi.responses import PlainTextResponse
from faster_whisper import WhisperModel
import tempfile, os, soundfile as sf

app = FastAPI()
# Good CPU default; use "base.en" if tiny CPU, or "medium" if you have a strong machine
model = WhisperModel("small.en", compute_type="int8")

@app.post("/transcribe", response_class=PlainTextResponse)
async def transcribe(file: UploadFile = File(...)):
    # save upload to temp file
    suffix = os.path.splitext(file.filename or "")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        path = tmp.name

    # load samples and run transcription
    # audio, _sr = sf.read(path)
    segments, _info = model.transcribe(path, language="en", vad_filter=True)
    text = " ".join(s.text.strip() for s in segments).strip()

    os.unlink(path)
    return text
