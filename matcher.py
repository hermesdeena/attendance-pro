import numpy as np


def cosine_similarity(a: list, b: list) -> float:
    """Computes spatial cosine alignment between two multi-dimensional feature matrices."""
    a = np.asarray(a)
    b = np.asarray(b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        return -1.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def find_best_match(query_embedding: list, embedding_map: dict, threshold: float = 0.6) -> tuple:
    """Evaluates an evaluation matrix returning the target matching record signature."""
    if not embedding_map:
        return None, 0.0

    query_embedding = np.asarray(query_embedding)
    best_student_id = None
    best_score = -1.0

    for student_id, embeddings in embedding_map.items():
        for emb in embeddings:
            score = cosine_similarity(query_embedding, emb)
            if score > best_score:
                best_score = score
                best_student_id = student_id

    if best_score >= threshold:
        return best_student_id, best_score
    return None, best_score
