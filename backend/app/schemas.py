from pydantic import BaseModel
from typing import List


class SourceChunk(BaseModel):
    document_id: int
    filename: str
    chunk_text: str
    similarity_score: float
    rerank_score: float


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]


class DocumentResponse(BaseModel):
    id: int
    filename: str

    class Config:
        from_attributes = True