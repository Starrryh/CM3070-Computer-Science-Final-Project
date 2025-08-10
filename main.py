# main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware

from whisper_utils import webm_to_wav_bytes, transcribe_wav_bytes
from sentiment_utils import analyze_sentiment

from openai_utils import _client as openai_client, DEPLOYMENT, _SYSTEM_PROMPT

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return Response("OK", media_type="text/plain")

@app.post("/api/transcribe")
async def transcribe(req: Request):
    try:
        body = await req.body()
        ctype = req.headers.get("content-type")
        print(f"[transcribe] bytes={len(body) if body else 0} content-type={ctype}")
        if not body or len(body) < 1000:
            return JSONResponse({"error": f"empty audio (size={len(body) if body else 0})"}, status_code=400)
        wav = webm_to_wav_bytes(body)
        text = transcribe_wav_bytes(wav, "en")
        return JSONResponse({"text": text})
    except Exception as e:
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)

@app.post("/api/advise")
async def advise(req: Request):
    try:
        data = await req.json()
        user_text = (data.get("text") or "").strip()
        if not user_text:
            return JSONResponse({"error": "missing text"}, status_code=400)

        # 1) Sentiment Analysis
        senti = analyze_sentiment(user_text)   # {'label': 'positive|neutral|negative', 'score': 0.xx}
        tone_hint = (
            f"User sentiment appears {senti['label']} (confidence {senti['score']:.2f}). "
            f"Adjust tone accordingly; be especially empathetic and clear if negative."
        )

        # 2) Generating advice with Azure OpenAI (System + Tone instruction + User input)
        resp = openai_client.chat.completions.create(
            model=DEPLOYMENT,
            temperature=0.4,
            max_tokens=900,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "system", "content": tone_hint},
                {"role": "user", "content": user_text},
            ],
        )
        advice = (resp.choices[0].message.content or "").strip()
        return JSONResponse({"advice": advice, "sentiment": senti})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
