from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    roll_number = Column(String, unique=True, nullable=False, index=True)

    enrollments = relationship(
        "Enrollment", back_populates="student", cascade="all, delete-orphan")
    attendances = relationship(
        "Attendance", back_populates="student", cascade="all, delete-orphan")
    embeddings = relationship(
        "FaceEmbedding", back_populates="student", cascade="all, delete-orphan")


class Section(Base):
    __tablename__ = "sections"

    id = Column(Integer, primary_key=True, index=True)
    subject_name = Column(String, nullable=False)
    faculty_name = Column(String, nullable=False)
    time_slot = Column(String, nullable=True)
    classroom = Column(String, nullable=True)

    sessions = relationship(
        "Session", back_populates="section", cascade="all, delete-orphan")


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey(
        "students.id", ondelete="CASCADE"), nullable=False)
    section_id = Column(Integer, ForeignKey(
        "sections.id", ondelete="CASCADE"), nullable=False)

    student = relationship("Student", back_populates="enrollments")

    __table_args__ = (
        UniqueConstraint('student_id', 'section_id', name='unique_enrollment'),
    )


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    section_id = Column(Integer, ForeignKey(
        "sections.id", ondelete="CASCADE"), nullable=False)
    date = Column(String, nullable=False)
    status = Column(String, default="ACTIVE", nullable=False)

    section = relationship("Section", back_populates="sessions")
    attendances = relationship(
        "Attendance", back_populates="session", cascade="all, delete-orphan")
    unknown_logs = relationship(
        "UnknownLog", back_populates="session", cascade="all, delete-orphan")


class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey(
        "sessions.id", ondelete="CASCADE"), nullable=False)
    student_id = Column(Integer, ForeignKey(
        "students.id", ondelete="CASCADE"), nullable=False)
    status = Column(String, nullable=False)
    scan_type = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    student = relationship("Student", back_populates="attendances")
    session = relationship("Session", back_populates="attendances")

    __table_args__ = (
        UniqueConstraint('session_id', 'student_id',
                         'scan_type', name='unique_attendance'),
    )


class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey(
        "students.id", ondelete="CASCADE"), nullable=False)
    embedding_vector = Column(String, nullable=False)

    student = relationship("Student", back_populates="embeddings")


class UnknownLog(Base):
    __tablename__ = "unknown_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey(
        "sessions.id", ondelete="CASCADE"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("Session", back_populates="unknown_logs")
