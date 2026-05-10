import os
import shutil

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    Depends,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import (
    Base,
    engine,
    get_db
)

from app.models import (
    Document,
    DocumentChunk
)

from app.schemas import (
    AskResponse,
    DocumentResponse
)

from app.document_parser import (
    extract_text_from_pdf,
    extract_text_from_txt
)

from app.chunker import chunk_text

from app.embedding_service import create_embedding

from app.rag_service import (
    retrieve_relevant_chunks,
    generate_answer
)

app = FastAPI(
    title="AI Enterprise Knowledge Assistant"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploaded_files"

os.makedirs(
    UPLOAD_DIR,
    exist_ok=True
)


@app.on_event("startup")
def startup():

    with engine.connect() as connection:
        connection.execute(
            text(
                "CREATE EXTENSION IF NOT EXISTS vector"
            )
        )

        connection.commit()

    Base.metadata.create_all(bind=engine)


@app.get("/")
def health_check():

    return {
        "message": "Backend running successfully"
    }


@app.post(
    "/documents/upload",
    response_model=DocumentResponse
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    extension = file.filename.split(".")[-1].lower()

    if extension not in ["pdf", "txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT supported"
        )

    file_path = os.path.join(
        UPLOAD_DIR,
        file.filename
    )

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(
            file.file,
            buffer
        )

    try:

        if extension == "pdf":
            document_text = extract_text_from_pdf(
                file_path
            )
        else:
            document_text = extract_text_from_txt(
                file_path
            )

        if not document_text:
            raise HTTPException(
                status_code=400,
                detail="Could not extract text"
            )

        document = Document(
            filename=file.filename,
            content_type=file.content_type
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        chunks = chunk_text(document_text)

        for index, chunk in enumerate(chunks):

            embedding = create_embedding(chunk)

            document_chunk = DocumentChunk(
                document_id=document.id,
                chunk_text=chunk,
                chunk_index=index,
                embedding=embedding
            )

            db.add(document_chunk)

        db.commit()

        return document

    except Exception as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        if os.path.exists(file_path):
            os.remove(file_path)


@app.get(
    "/documents",
    response_model=list[DocumentResponse]
)
def get_documents(
    db: Session = Depends(get_db)
):

    return (
        db.query(Document)
        .order_by(Document.id.desc())
        .all()
    )


@app.post(
    "/ask",
    response_model=AskResponse
)
def ask_question(
    question: str = Form(...),
    db: Session = Depends(get_db)
):

    if not question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question required"
        )

    sources = retrieve_relevant_chunks(
        db,
        question
    )

    if not sources:
        return {
            "answer":
                "I could not find this information in the uploaded documents.",
            "sources": []
        }

    answer = generate_answer(
        question,
        sources
    )

    return {
        "answer": answer,
        "sources": sources
    }