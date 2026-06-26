from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
import models
import json


def get_embeddings_by_section(db: Session, section_id: int) -> dict:
    """Retrieves all registered face embeddings for a given section roster."""
    students = (
        db.query(models.Student)
        .join(models.Enrollment)
        .filter(models.Enrollment.section_id == section_id)
        .all()
    )
    student_ids = [s.id for s in students]
    if not student_ids:
        return {}

    embeddings = (
        db.query(models.FaceEmbedding)
        .filter(models.FaceEmbedding.student_id.in_(student_ids))
        .all()
    )

    mapping = {}
    for emb in embeddings:
        mapping.setdefault(emb.student_id, []).append(
            json.loads(emb.embedding_vector))
    return mapping


def mark_attendance(db: Session, session_id: int, student_id: int, scan_type: str) -> str:
    """Logs individual session check-ins preventing operational duplicate scans."""
    existing = db.query(models.Attendance).filter_by(
        session_id=session_id,
        student_id=student_id,
        scan_type=scan_type
    ).first()

    if existing:
        return "ALREADY_MARKED"

    record = models.Attendance(
        session_id=session_id,
        student_id=student_id,
        status="PRESENT",
        scan_type=scan_type
    )
    db.add(record)
    try:
        db.commit()
        return "MARKED"
    except SQLAlchemyError:
        db.rollback()
        return "ERROR"


def save_embeddings(db: Session, student_id: int, embeddings: list) -> str:
    """Updates biometric records per student id through safe deletion and override."""
    try:
        db.query(models.FaceEmbedding).filter(
            models.FaceEmbedding.student_id == student_id
        ).delete()

        for emb in embeddings:
            db.add(models.FaceEmbedding(
                student_id=student_id,
                embedding_vector=json.dumps(emb)
            ))
        db.commit()
        return "SUCCESS"
    except SQLAlchemyError:
        db.rollback()
        return "ERROR"
