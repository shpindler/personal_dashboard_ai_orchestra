from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any, Dict, Optional, List
from uuid import UUID


class EventResponse(BaseModel):
    """Схема для ответа API (чтение)"""
    id: int
    agent_name: str
    payload: Dict[str, Any]  # или dict
    created_at: datetime
    
    class Config:
        from_attributes = True


class OllamaRequest(BaseModel):
    model: str = "phi"
    prompt: str
    system: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 500
    top_p: float = 0.9
    top_k: int = 40
    stream: bool = False
    options: Optional[Dict[str, Any]] = None


class OllamaResponse(BaseModel):
    model: str
    response: str
    created_at: str
    done: bool
    context: Optional[List[int]] = None
    total_duration: Optional[int] = None
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    prompt_eval_duration: Optional[int] = None
    eval_count: Optional[int] = None
    eval_duration: Optional[int] = None


class ModelInfo(BaseModel):
    name: str
    modified_at: str
    size: int
    digest: str
    details: Dict[str, Any]


class CriticRequest(BaseModel):
    idea: str