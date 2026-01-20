from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
import sqlite3

app = FastAPI()

# Prosta baza SQLite
CONN = sqlite3.connect("logs.db", check_same_thread=False)
CURSOR = CONN.cursor()
CURSOR.execute("CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, msg TEXT, user TEXT, timestamp TEXT)")
CONN.commit()

class LogEntry(BaseModel):
    msg: str
    user: str = "system"

@app.post("/log")
def create_log(entry: LogEntry):
    ts = datetime.now().isoformat()
    CURSOR.execute("INSERT INTO logs (msg, user, timestamp) VALUES (?, ?, ?)", (entry.msg, entry.user, ts))
    CONN.commit()
    return {"status": "logged"}

@app.get("/logs")
def get_logs():
    CURSOR.execute("SELECT * FROM logs ORDER BY id DESC")
    logs = [{"id": row[0], "msg": row[1], "user": row[2], "timestamp": row[3]} for row in CURSOR.fetchall()]
    return logs

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)