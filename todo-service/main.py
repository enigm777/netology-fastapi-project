# ToDo сервис

# хранит задачи в sqlite

import sqlite3
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

# путь к базе данных (по умолчанию /app/data, можно поменять переменной окружения DATA_DIR — удобно для тестов)
db_dir = os.environ.get("DATA_DIR", "/app/data")
os.makedirs(db_dir, exist_ok=True)
db_file = db_dir + "/todo.db"

# создаем таблицу если её нет
conn = sqlite3.connect(db_file)
conn.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT, completed INTEGER DEFAULT 0)")
conn.commit()
conn.close()


# модель для создания задачи
class Item(BaseModel):
    title: str
    description: str = None
    completed: bool = False


# модель для обновления задачи (тут все поля не обязательные)
class ItemUpdate(BaseModel):
    title: str = None
    description: str = None
    completed: bool = None


# создать задачу
@app.post("/items")
def create_item(item: Item):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    # сохраняем задачу в базу
    c.execute("INSERT INTO items (title, description, completed) VALUES (?, ?, ?)", (item.title, item.description, 1 if item.completed else 0))
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    # возвращаем то что создали
    return {"id": new_id, "title": item.title, "description": item.description, "completed": item.completed}


# получить все задачи
@app.get("/items")
def get_all_items():
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("SELECT * FROM items")
    rows = c.fetchall()
    conn.close()
    # собираем список задач
    result = []
    for row in rows:
        task = {}
        task["id"] = row[0]
        task["title"] = row[1]
        task["description"] = row[2]
        task["completed"] = bool(row[3])
        result.append(task)
    return result


# получить одну задачу по id
@app.get("/items/{item_id}")
def get_item(item_id: int):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    row = c.fetchone()
    conn.close()
    # если задачи нет то ошибка
    if row == None:
        return JSONResponse(status_code=404, content={"error": "задача не найдена"})
    return {"id": row[0], "title": row[1], "description": row[2], "completed": bool(row[3])}


# обновить задачу
@app.put("/items/{item_id}")
def update_item(item_id: int, item: ItemUpdate):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    # сначала ищем задачу
    c.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    row = c.fetchone()
    if row == None:
        conn.close()
        return JSONResponse(status_code=404, content={"error": "задача не найдена"})
    # берем старые значения
    title = row[1]
    description = row[2]
    completed = row[3]
    # меняем только то что прислали
    if item.title != None:
        title = item.title
    if item.description != None:
        description = item.description
    if item.completed != None:
        completed = 1 if item.completed else 0
    c.execute("UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?", (title, description, completed, item_id))
    conn.commit()
    conn.close()
    return {"id": item_id, "title": title, "description": description, "completed": bool(completed)}


# удалить задачу
@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    conn = sqlite3.connect(db_file)
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    row = c.fetchone()
    if row == None:
        conn.close()
        return JSONResponse(status_code=404, content={"error": "задача не найдена"})
    c.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return {"message": "задача удалена"}
