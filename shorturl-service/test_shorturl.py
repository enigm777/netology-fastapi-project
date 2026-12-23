# unit tests для shorturl-сервиса
# запуск из папки shorturl-service: python -m pytest test_shorturl.py -v

import os
import tempfile

# делаем временную папку для базы чтобы не трогать /app/data
# это надо сделать ДО импорта main, потому что main подключается к базе при импорте
os.environ["DATA_DIR"] = tempfile.mkdtemp()

from fastapi.testclient import TestClient
from main import app

# тест клиент
client = TestClient(app)


# тест для создания короткой ссылки
def test_shorten_url():
    response = client.post("/shorten", json={"url": "https://www.google.com"})
    assert response.status_code == 200
    data = response.json()
    assert "short_id" in data
    assert "short_url" in data
    assert "full_url" in data
    assert data["full_url"] == "https://www.google.com"


# тест для получения статистики
def test_get_stats():
    # сначала создадим ссылку
    create_response = client.post("/shorten", json={"url": "https://yandex.ru"})
    short_id = create_response.json()["short_id"]

    # получим статистику
    response = client.get(f"/stats/{short_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["short_id"] == short_id
    assert data["full_url"] == "https://yandex.ru"


# тест для статистики несуществующей ссылки
def test_get_stats_not_found():
    response = client.get("/stats/notexist123")
    assert response.status_code == 404


# тест для редиректа
def test_redirect():
    # создадим ссылку
    create_response = client.post("/shorten", json={"url": "https://github.com"})
    short_id = create_response.json()["short_id"]

    # попробуем перейти (follow_redirects=False чтобы увидеть редирект)
    response = client.get(f"/{short_id}", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://github.com"


# тест для редиректа несуществующей ссылки
def test_redirect_not_found():
    response = client.get("/nonexistent", follow_redirects=False)
    assert response.status_code == 404


# тест создания нескольких ссылок — все id должны быть разными
def test_create_multiple_urls():
    urls = ["https://site1.com", "https://site2.com", "https://site3.com"]
    short_ids = []

    for url in urls:
        response = client.post("/shorten", json={"url": url})
        assert response.status_code == 200
        data = response.json()
        short_ids.append(data["short_id"])

    # проверим что все разные
    assert len(set(short_ids)) == 3


# тест с пустым url — это просто строка, pydantic пропустит, поэтому 200
def test_shorten_empty_url():
    response = client.post("/shorten", json={"url": ""})
    assert response.status_code == 200
