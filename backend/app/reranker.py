from sentence_transformers import CrossEncoder

reranker_model = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


def rerank_documents(
    question: str,
    retrieved_chunks: list[dict]
) -> list[dict]:

    if not retrieved_chunks:
        return []

    pairs = [
        (question, chunk["chunk_text"])
        for chunk in retrieved_chunks
    ]

    scores = reranker_model.predict(pairs)

    reranked = []

    for chunk, score in zip(retrieved_chunks, scores):
        chunk["rerank_score"] = float(score)
        reranked.append(chunk)

    reranked.sort(
        key=lambda x: x["rerank_score"],
        reverse=True
    )

    return reranked