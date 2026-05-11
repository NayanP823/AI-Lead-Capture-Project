import os
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

# Import processor after updating search paths if needed
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.processor import process_whatsapp_message

load_dotenv()
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")

app = FastAPI(title="Orbo WhatsCRM", version="1.0", description="AI Lead Capture System")

@app.get("/webhook")
async def verify_webhook(request: Request):
    """
    Endpoint for WhatsApp webhook verification challenge from Meta.
    """
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    print(f"--- Meta Verification Webhook Hit ---")
    print(f"Received Token: {token}")
    print(f"Expected Token: {WHATSAPP_VERIFY_TOKEN}")
    print(f"-------------------------------------")

    if mode and token:
        if mode == "subscribe" and token == WHATSAPP_VERIFY_TOKEN:
            return PlainTextResponse(content=challenge, status_code=200)
        else:
            raise HTTPException(status_code=403, detail="Verification failed")
    raise HTTPException(status_code=400, detail="Invalid request")

@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receives incoming WhatsApp messages (text or multimedia payloads).
    Returns 200 OK immediately and processes message in the background.
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"status": "invalid json body format"})
        
    if "object" in body and body["object"] == "whatsapp_business_account":
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                if "messages" in value:
                    for msg in value.get("messages", []):
                        # Asynchronous dispatch using BackgroundTasks
                        background_tasks.add_task(process_whatsapp_message, msg)
                        
        return JSONResponse(status_code=200, content={"status": "success"})
    
    return JSONResponse(status_code=404, content={"status": "not found"})

if __name__ == "__main__":
    import uvicorn
    # run with: python src/main.py
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
