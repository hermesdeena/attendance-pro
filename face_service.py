import cv2
import numpy as np
import time
from insightface.app import FaceAnalysis

face_app = None


def get_face_app():
    global face_app
    if face_app is None:
        face_app = FaceAnalysis(
            name="buffalo_l",
            providers=['CPUExecutionProvider']
        )
        face_app.prepare(ctx_id=0)
    return face_app


def get_embedding(image: np.ndarray) -> dict:
    """Extracts normalization matrix profiles from a single visual bitmap frame."""
    app = get_face_app()
    faces = app.get(image)

    if len(faces) == 0:
        return {"status": "NO_FACE"}
    if len(faces) > 1:
        return {"status": "MULTI_FACE"}

    embedding = faces[0].embedding
    embedding = embedding / np.linalg.norm(embedding)
    return {
        "status": "OK",
        "embedding": embedding.tolist()
    }


def capture_embeddings(num_samples: int = 5, max_attempts: int = 30) -> dict:
    """Captures continuous vector matrix streams via physical capture driver inputs."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return {"status": "CAMERA_ERROR"}

    embeddings = []
    attempts = 0
    time.sleep(1)

    try:
        while len(embeddings) < num_samples and attempts < max_attempts:
            ret, frame = cap.read()
            attempts += 1
            if not ret:
                break
            result = get_embedding(frame)
            if result["status"] == "OK":
                embeddings.append(result["embedding"])
            time.sleep(0.3)
    finally:
        cap.release()

    if len(embeddings) == 0:
        return {"status": "FAILED"}
    return {"status": "SUCCESS", "embeddings": embeddings}


def capture_single_frame() -> np.ndarray:
    """Retrieves an isolated camera layout input layer passing it down to parsing pipelines."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return None
    try:
        for _ in range(5):
            cap.read()
        ret, frame = cap.read()
    finally:
        cap.release()
    return frame if ret else None
