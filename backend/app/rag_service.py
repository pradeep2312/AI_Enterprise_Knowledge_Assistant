import os

from dotenv import load_dotenv
from openai import OpenAI
from sqlalchemy.orm import Session

from app.embedding_service import create_embedding
from app.models import DocumentChunk, Document
from app.reranker import rerank_documents

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)


def retrieve_relevant_chunks(
    db: Session,
    question: str,
    limit: int = 10
):

    question_embedding = create_embedding(question)

    results = (
        db.query(
            DocumentChunk,
            Document.filename,
            DocumentChunk.embedding.cosine_distance(
                question_embedding
            ).label("distance")
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .order_by(
            DocumentChunk.embedding.cosine_distance(
                question_embedding
            )
        )
        .limit(limit)
        .all()
    )

    retrieved_chunks = []

    for chunk, filename, distance in results:

        similarity_score = 1 - distance

        retrieved_chunks.append({
            "document_id": chunk.document_id,
            "filename": filename,
            "chunk_text": chunk.chunk_text,
            "similarity_score": round(similarity_score, 4)
        })

    reranked_chunks = rerank_documents(
        question,
        retrieved_chunks
    )

    return reranked_chunks[:5]


def generate_answer(
    question: str,
    sources: list[dict]
) -> str:

    context = "\n\n".join(
        [
            f"""
Source File:
{source['filename']}

Content:
{source['chunk_text']}
"""
            for source in sources
        ]
    )

    prompt = f"""
You are an enterprise AI assistant.

Answer ONLY from the provided context.

Rules:
- Do not hallucinate
- Do not invent information
- If answer is unavailable, say:
  "I could not find this information in the uploaded documents."

Context:
{context}

Question:
{question}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",

        messages=[
            {
                "role": "system",
                "content": "You answer only from enterprise documents."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        temperature=0.2
    )

    return response.choices[0].message.content