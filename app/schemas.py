from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from .models import Status

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6)

class TopicCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

class TopicOut(TopicCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    status: Status = Status.new
    topic_id: int | None = None
    assignee_id: int | None = None

class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    topic_id: int | None = None
    assignee_id: int | None = None

class StatusUpdate(BaseModel):
    status: Status

class TaskOut(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime
