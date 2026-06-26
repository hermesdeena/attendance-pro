import os
import csv
from io import StringIO
from datetime import datetime
from fastapi import FastAPI, Depends, Request, Form, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

import models
import crud
import face_service
from matcher import find_best_match
from database import engine, SessionLocal, Base

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AttendancePro Core")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount(
    "/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
async def root():
    return RedirectResponse(url="/login")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@app.post("/login")
async def login_action(username: str = Form(...), password: str = Form(...)):
    if username == "admin" and password == "admin":
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(url="/login?error=1", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    sections = db.query(models.Section).all()
    students = db.query(models.Student).all()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"sections": sections, "students": students}
    )


@app.post("/students/new")
async def create_student(name: str = Form(...), roll_number: str = Form(...), db: Session = Depends(get_db)):
    existing = db.query(models.Student).filter(
        models.Student.roll_number == roll_number).first()
    if existing:
        return RedirectResponse(url="/dashboard?msg=Roll number already exists&type=error", status_code=status.HTTP_303_SEE_OTHER)
    try:
        db.add(models.Student(name=name, roll_number=roll_number))
        db.commit()
        return RedirectResponse(url="/dashboard?msg=Student added successfully&type=success", status_code=status.HTTP_303_SEE_OTHER)
    except Exception:
        db.rollback()
        return RedirectResponse(url="/dashboard?msg=Database error&type=error", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/enrollments/new", response_class=HTMLResponse)
async def enroll_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request,
        name="enroll_student.html",
        context={
            "students": db.query(models.Student).all(),
            "sections": db.query(models.Section).all()
        }
    )


@app.post("/enrollments/new")
async def enroll_action(student_id: int = Form(...), section_id: int = Form(...), db: Session = Depends(get_db)):
    exists = db.query(models.Enrollment).filter_by(
        student_id=student_id, section_id=section_id).first()
    if not exists:
        db.add(models.Enrollment(student_id=student_id, section_id=section_id))
        try:
            db.commit()
        except Exception:
            db.rollback()
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/sections/new")
async def create_section(
    subject_name: str = Form(...),
    faculty_name: str = Form(...),
    time_slot: str = Form(""),
    classroom: str = Form(""),
    db: Session = Depends(get_db)
):
    db.add(models.Section(
        subject_name=subject_name,
        faculty_name=faculty_name,
        time_slot=time_slot,
        classroom=classroom
    ))
    try:
        db.commit()
    except Exception:
        db.rollback()
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/session/start")
async def start_session(section_id: int = Form(...), db: Session = Depends(get_db)):
    new_session = models.Session(
        section_id=section_id,
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        status="ACTIVE"
    )
    db.add(new_session)
    try:
        db.commit()
        db.refresh(new_session)
    except Exception:
        db.rollback()
        return RedirectResponse(url="/dashboard", status_code=303)
    return RedirectResponse(url=f"/session/{new_session.id}", status_code=303)


@app.post("/session/end/{session_id}")
async def end_session(session_id: int, db: Session = Depends(get_db)):
    session = db.query(models.Session).filter(
        models.Session.id == session_id).first()
    if session:
        session.status = "CLOSED"
        try:
            db.commit()
        except Exception:
            db.rollback()
    return RedirectResponse(url=f"/report/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/session/{session_id}", response_class=HTMLResponse)
async def view_session(session_id: int, request: Request, db: Session = Depends(get_db)):
    session = db.query(models.Session).filter(
        models.Session.id == session_id).first()
    if not session:
        return RedirectResponse(url="/dashboard")
    if session.status == "CLOSED":
        return RedirectResponse(url=f"/report/{session_id}")

    section = db.query(models.Section).filter(
        models.Section.id == session.section_id).first()
    if not section:
        return RedirectResponse(url="/dashboard")

    students = db.query(models.Student).join(models.Enrollment).filter(
        models.Enrollment.section_id == section.id).all()
    records = db.query(models.Attendance).filter(
        models.Attendance.session_id == session.id).all()

    attendance_map = {}
    for r in records:
        attendance_map.setdefault(
            r.student_id, {"BASELINE": False, "RANDOM": False})
        attendance_map[r.student_id][r.scan_type] = True

    final_status = {}
    for s in students:
        scans = attendance_map.get(s.id, {"BASELINE": False, "RANDOM": False})
        if scans["BASELINE"] and scans["RANDOM"]:
            final_status[s.id] = "PRESENT"
        elif scans["BASELINE"]:
            final_status[s.id] = "LEFT_EARLY"
        elif scans["RANDOM"]:
            final_status[s.id] = "LATE"
        else:
            final_status[s.id] = "ABSENT"

    return templates.TemplateResponse(request=request, name="session.html",
                                      context={"session": session, "section": section, "students": students, "final_status": final_status})


@app.get("/scan/{session_id}/{scan_type}")
async def scan_attendance(session_id: int, scan_type: str, db: Session = Depends(get_db)):
    session = db.query(models.Session).filter(
        models.Session.id == session_id).first()
    if not session or session.status == "CLOSED":
        return {"status": "SESSION_CLOSED"}

    embedding_map = crud.get_embeddings_by_section(db, session.section_id)
    frame = await run_in_threadpool(face_service.capture_single_frame)
    if frame is None:
        return {"status": "CAMERA_ERROR"}

    result = face_service.get_embedding(frame)
    if result["status"] != "OK":
        return {"status": result["status"]}

    query_emb = result["embedding"]
    student_id, score = find_best_match(query_emb, embedding_map)

    if student_id:
        res = crud.mark_attendance(db, session_id, student_id, scan_type)
        if res in ["ALREADY_MARKED", "ERROR"]:
            return {"status": res}
        student = db.query(models.Student).filter(
            models.Student.id == student_id).first()
        return {"status": "MATCH", "name": student.name, "confidence": round(float(score), 2)}

    try:
        db.add(models.UnknownLog(session_id=session_id))
        db.commit()
    except Exception:
        db.rollback()
    return {"status": "UNKNOWN"}


@app.get("/report/{session_id}", response_class=HTMLResponse)
async def generate_report(session_id: int, request: Request, db: Session = Depends(get_db)):
    session = db.query(models.Session).filter(
        models.Session.id == session_id).first()
    if not session:
        return RedirectResponse(url="/dashboard")

    section = db.query(models.Section).filter(
        models.Section.id == session.section_id).first()
    if not section:
        return RedirectResponse(url="/dashboard")

    students = db.query(models.Student).join(models.Enrollment).filter(
        models.Enrollment.section_id == session.section_id).all()
    records = db.query(models.Attendance).filter(
        models.Attendance.session_id == session_id).all()

    attendance_map = {}
    for r in records:
        attendance_map.setdefault(
            r.student_id, {"BASELINE": False, "RANDOM": False})
        attendance_map[r.student_id][r.scan_type] = True

    report_data = []
    for s in students:
        scans = attendance_map.get(s.id, {"BASELINE": False, "RANDOM": False})
        status_str = "PRESENT" if scans["BASELINE"] and scans["RANDOM"] \
            else "LEFT_EARLY" if scans["BASELINE"] \
            else "LATE" if scans["RANDOM"] \
            else "ABSENT"
        report_data.append(
            {"name": s.name, "roll": s.roll_number, "status": status_str})

    return templates.TemplateResponse(request=request, name="report.html",
                                      context={"report": report_data, "session": session, "section": section})


@app.get("/export/{session_id}")
async def export_csv(session_id: int, db: Session = Depends(get_db)):
    session = db.query(models.Session).filter(
        models.Session.id == session_id).first()
    if not session:
        return RedirectResponse(url="/dashboard")

    students = db.query(models.Student).join(models.Enrollment).filter(
        models.Enrollment.section_id == session.section_id).all()
    records = db.query(models.Attendance).filter(
        models.Attendance.session_id == session_id).all()

    attendance_map = {}
    for r in records:
        attendance_map.setdefault(
            r.student_id, {"BASELINE": False, "RANDOM": False})
        attendance_map[r.student_id][r.scan_type] = True

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Student Name", "Roll Number", "Status"])

    for s in students:
        scans = attendance_map.get(s.id, {"BASELINE": False, "RANDOM": False})
        status_str = "PRESENT" if scans["BASELINE"] and scans["RANDOM"] \
            else "LEFT_EARLY" if scans["BASELINE"] \
            else "LATE" if scans["RANDOM"] \
            else "ABSENT"
        writer.writerow([s.name, s.roll_number, status_str])

    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=report_{session_id}.csv"}
    )


@app.get("/register-face/{student_id}")
async def register_face(student_id: int, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(
        models.Student.id == student_id).first()
    if not student:
        return {"status": "ERROR", "error": "Student not found"}

    result = await run_in_threadpool(face_service.capture_embeddings)
    if result["status"] != "SUCCESS":
        return {"status": "ERROR", "error": "Camera capture failed"}

    save_status = crud.save_embeddings(db, student_id, result["embeddings"])
    if save_status != "SUCCESS":
        return {"status": "ERROR", "error": "Database save failed"}
    return {"status": "SUCCESS"}
