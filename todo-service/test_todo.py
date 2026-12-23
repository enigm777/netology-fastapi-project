# unit tests для todo-сервиса
# запуск из папки todo-service: python -m pytest test_todo.py -v

import os
import tempfile

# делаем временную папку для базы чтобы не трогать /app/data
# это надо сделать ДО импорта main, потому что main подключается к базе при импорте
os.environ["DATA_DIR"] = tempfile.mkdtemp()

from fastapi.testclient import TestClient
from main import app

# тест клиент
client = TestClient(app)


# тест для создания задачи
def test_create_item():
    response = client.post("/items", json={"title": "проверить тесты", "description": "обязательно", "completed": False})
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "проверить тесты"
    assert data["description"] == "обязательно"
    assert data["completed"] == False
    assert "id" in data


# тест для получения всех задач
def test_get_all_items():
    response = client.get("/items")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # должен быть как минимум один элемент после предыдущего теста
    assert len(data) >= 1


# тест для получения одной задачи по id
def test_get_item_by_id():
    # сначала создадим задачу
    create_response = client.post("/items", json={"title": "тестовая задача", "completed": False})
    item_id = create_response.json()["id"]

    # получим её
    response = client.get(f"/items/{item_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["title"] == "тестовая задача"


# тест для получения несуществующей задачи
def test_get_item_not_found():
    response = client.get("/items/99999")
    assert response.status_code == 404


# тест для обновления задачи
def test_update_item():
    # создадим задачу
    create_response = client.post("/items", json={"title": "старое название", "completed": False})
    item_id = create_response.json()["id"]

    # обновим её
    response = client.put(f"/items/{item_id}", json={"title": "новое название", "completed": True})
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "новое название"
    assert data["completed"] == True


# тест для удаления задачи
def test_delete_item():
    # создадим задачу
    create_response = client.post("/items", json={"title": "удалить меня", "completed": False})
    item_id = create_response.json()["id"]

    # удалим её
    response = client.delete(f"/items/{item_id}")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data

    # проверим что её нет
    get_response = client.get(f"/items/{item_id}")
    assert get_response.status_code == 404


# тест без заголовка — pydantic должен вернуть 422
def test_create_item_without_title():
    response = client.post("/items", json={"description": "без заголовка"})
    assert response.status_code == 422


# тест с обновлением несуществующей задачи
def test_update_item_not_found():
    response = client.put("/items/99999", json={"title": "ничего"})
    assert response.status_code == 404
