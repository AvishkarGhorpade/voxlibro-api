from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import edge_tts
import asyncio
import io

app = FastAPI(title="VoxLibro TTS API")

class TTSRequest(BaseModel):
    text: str
    voice: str = "en-US-JennyNeural"
    speed: float = 1.0

@app.get("/")
def root():
    return {"status": "VoxLibro TTS API running"}

@app.post("/tts")
async def text_to_speech(request: TTSRequest):
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    if len(request.text) > 5000:
        raise HTTPException(status_code=400, detail="Text too long, max 5000 chars")
    
    try:
        rate = f"+{int((request.speed - 1) * 100)}%" if request.speed >= 1 else f"{int((request.speed - 1) * 100)}%"
        communicate = edge_tts.Communicate(request.text, request.voice, rate=rate)
        
        audio_data = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data.write(chunk["data"])
        
        audio_data.seek(0)
        return StreamingResponse(
            audio_data,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "attachment; filename=audio.mp3"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/voices")
async def get_voices():
    voices = await edge_tts.list_voices()
    english_voices = [v for v in voices if v["Locale"].startswith("en")]
    return {"voices": english_voices}