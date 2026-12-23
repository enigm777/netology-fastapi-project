# сервис сокращения ссылок

# делает из длинной ссылки короткую

import sqlite3
import random
import string
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel

app = FastAPI()

# наша база данных (по умолчанию /app/data, можно поменять переменной окружения DATA_DIR — удобно для тестов)
db_dir = os.environ.get("DATA_DIR", "/app/data")
os.makedirs(db_dir, exist_ok=True)
db_file = db_dir + "/shorturl.db"

# создаем таблицу если её ещё нет
conn = sqlite3.connect(db_file)
conn.execute("CREATE TABLE IF NOT EXISTS urls (short_id TEXT PRIMARY KEY, full_url TEXT NOT NULL, created_at TEXT)")
conn.commit()
conn.close()


# то что присылают в POST /shorten
class UrlBody(BaseModel):
    url: str


# функция для генерации короткого id
def make_short_id():
    letters = string.ascii_letters + string.digits
    s = ""
    for i in range(6):
        s = s + random.choice(letters)
    return s


# сделать короткую ссылку
@app.post("/shorten")
def shorten(body: UrlBody):
    long_url = body.url
    # генерируем id пока не найдем свободный
    short_id = make_short_id()
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    while True:
        c.execute("SELECT * FROM urls WHERE short_id = ?", (short_id,))
        if c.fetchone() == None:
            break
        short_id = make_short_id()
    # сохраняем в базу
    c.execute("INSERT INTO urls (short_id, full_url, created_at) VALUES (?, ?, ?)", (short_id, long_url, str(random.randint(1000000, 9999999))))
    conn.commit()
    conn.close()
    # возвращаем короткую ссылку
    return {"short_id": short_id, "short_url": "http://localhost/" + short_id, "full_url": long_url}


# информация о ссылке
@app.get("/stats/{short_id}")
def stats(short_id: str):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("SELECT * FROM urls WHERE short_id = ?", (short_id,))
    row = c.fetchone()
    conn.close()
    # если ссылки нет
    if row == None:
        return JSONResponse(status_code=404, content={"error": "ссылка не найдена"})
    info = {}
    info["short_id"] = row[0]
    info["full_url"] = row[1]
    info["created_at"] = row[2]
    return info


# редирект на полный url
@app.get("/{short_id}")
def go_to_url(short_id: str):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("SELECT full_url FROM urls WHERE short_id = ?", (short_id,))
    row = c.fetchone()
    conn.close()
    if row == None:
        return JSONResponse(status_code=404, content={"error": "ссылка не найдена"})
    # переадресуем пользователя
    return RedirectResponse(url=row[0])
