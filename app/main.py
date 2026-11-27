from fastapi import FastAPI, Depends, HTTPException, Query, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import schemas, analytics
from .auth import hash_password, verify_password, create_token, current_user
from .database import get_db
from .models import Task, Topic, User, Status

app = FastAPI(title="Task Tracker")

@app.post("/auth/register", status_code=201)
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    u = User(username=data.username, password_hash=hash_password(data.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username taken")
    return {"id": u.id, "username": u.username}

@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.username == form.username))
    if not u or not verify_password(form.password, u.password_hash):
        raise HTTPException(401, "Bad credentials")
    return {"access_token": create_token(u.username), "token_type": "bearer"}

@app.post("/topics", response_model=schemas.TopicOut, status_code=201)
def create_topic(data: schemas.TopicCreate, db: Session = Depends(get_db), _=Depends(current_user)):
    t = Topic(name=data.name)
    db.add(t)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Topic exists")
    return t

def _get(db, task_id):
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(404, "Task not found")
    return t

@app.post("/tasks", response_model=schemas.TaskOut, status_code=201)
def create_task(data: schemas.TaskCreate, db: Session = Depends(get_db), _=Depends(current_user)):
    t = Task(**data.model_dump())
    db.add(t)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Invalid topic or assignee")
    return t

@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(status: Status | None = None, topic_id: int | None = None, assignee_id: int | None = None,
               search: str | None = None, limit: int = Query(50, le=200), offset: int = 0,
               db: Session = Depends(get_db), _=Depends(current_user)):
    q = select(Task)
    if status: q = q.where(Task.status == status)
    if topic_id: q = q.where(Task.topic_id == topic_id)
    if assignee_id: q = q.where(Task.assignee_id == assignee_id)
    if search: q = q.where(Task.title.ilike(f"%{search}%"))  # parametrized by SQLAlchemy
    return db.scalars(q.order_by(Task.id).limit(limit).offset(offset)).all()

@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), _=Depends(current_user)):
    return _get(db, task_id)

@app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: int, data: schemas.TaskUpdate, db: Session = Depends(get_db), _=Depends(current_user)):
    t = _get(db, task_id)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(t, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Invalid topic or assignee")
    return t

@app.patch("/tasks/{task_id}/status", response_model=schemas.TaskOut)
def set_status(task_id: int, data: schemas.StatusUpdate, db: Session = Depends(get_db), _=Depends(current_user)):
    t = _get(db, task_id)
    t.status = data.status
    db.commit()
    return t

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), _=Depends(current_user)):
    db.delete(_get(db, task_id))
    db.commit()

@app.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db), _=Depends(current_user)):
    return analytics.summary(db)

@app.get("/analytics/chart")
def analytics_chart(by: str = Query("status", pattern="^(status|topic|assignee)$"),
                    db: Session = Depends(get_db), _=Depends(current_user)):
    return Response(analytics.chart_png(db, by), media_type="image/png")
