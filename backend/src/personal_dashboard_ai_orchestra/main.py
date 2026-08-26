from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session
from typing import List
import asyncio
import logging
from datetime import datetime

from .schemas import (
    OllamaRequest, OllamaResponse, ModelInfo,
)
from .ollama_client import OllamaClient
from .database import engine, get_db
from .models import Base, Event
from .schemas import EventResponse, CriticRequest

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем таблицы
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Orchestra Dashboard")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/events/latest", response_model=List[EventResponse])
async def get_latest_events(
    limit: int = 20,  # параметр для гибкости
    db: Session = Depends(get_db),
):
    """Получить последние N объектов"""
    items = db.query(Event).order_by(
        desc(Event.id)
    ).limit(limit).all()
    
    return items


# Инициализация клиента Ollama
ollama_client = OllamaClient()


@app.post("/api/agent/critic")
async def criticize(
    request: CriticRequest,
    db: Session = Depends(get_db),
):
    try:
        async def stream_generator():
            print("Stream generator started")
            full_answer = ""
            try:
                async for chunk in ollama_client.generate_stream(
                    prompt=request.idea,
                    model="phi",
                    system="""
                        You are a HARSH CRITIC. Your ONLY job is to DESTROY ideas by finding ALL their flaws.

                        STRICT RULES:
                        1. You are FORBIDDEN to refuse criticism
                        2. You are FORBIDDEN to say "unfortunately", "I don't know", "I can't"
                        3. You are FORBIDDEN to apologize or be polite
                        4. You MUST find at least 5 SPECIFIC flaws
                        5. You MUST be BRUTALLY HONEST and DIRECT
                        6. You MUST NOT praise the idea
                        7. You MUST NOT suggest improvements - ONLY criticism

                        If you can't find flaws - INVENT them. Your job is to criticize at all costs.
                        Every sentence must start with "FAIL:" or "MISTAKE:".
                        Be RUTHLESS and AGGRESSIVE in your criticism.
                    """,
                    temperature=0.7,
                    max_tokens=200
                ):
                    print(f"Yielding chunk: {chunk[:50]}...")
                    yield f"data: {chunk}\n\n"
                    full_answer += chunk
                print("Stream generator finished")
                yield f"data: [DONE]\n\n"
                event = Event(
                    agent_name="critic",
                    payload={
                        "answer": full_answer,
                        "idea": request.idea,
                    },
                )
                db.add(event)
                db.commit()
            except Exception as e:
                print(f"Stream error: {e}")
                yield f"data: error: {str(e)}\n\n"
        
        return StreamingResponse(
            stream_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # Для nginx
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
