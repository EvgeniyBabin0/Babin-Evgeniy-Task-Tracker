import io
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Task, Topic, User

def tasks_df(db: Session) -> pd.DataFrame:
    q = (select(Task.id, Task.status, Task.created_at, Topic.name.label("topic"), User.username.label("assignee"))
         .outerjoin(Topic, Task.topic_id == Topic.id).outerjoin(User, Task.assignee_id == User.id))
    df = pd.read_sql(q, db.connection())
    if not df.empty:
        df["status"] = df["status"].map(lambda s: getattr(s, "value", s))
    return df

def summary(db: Session) -> dict:
    df = tasks_df(db)
    if df.empty:
        return {"total": 0, "by_status": {}, "by_topic": {}, "by_assignee": {}, "done_percent": 0.0}
    g = lambda c: df[c].fillna("—").value_counts().to_dict()
    return {"total": int(len(df)), "by_status": g("status"), "by_topic": g("topic"),
            "by_assignee": g("assignee"), "done_percent": round(float((df.status == "done").mean() * 100), 1)}

def chart_png(db: Session, by: str = "status") -> bytes:
    df = tasks_df(db)
    fig, ax = plt.subplots(figsize=(7, 4))
    if df.empty:
        ax.text(0.5, 0.5, "No data", ha="center")
    else:
        d = df[by].fillna("—").value_counts().reset_index()
        d.columns = [by, "count"]
        sns.barplot(data=d, x=by, y="count", ax=ax)
        ax.set_title(f"Tasks by {by}")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()
