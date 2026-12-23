# netology-fastapi-project

итоговый проект. тут два микросервиса на fastapi, оба в докере, данные хранятся в sqlite в томах

## что тут есть

папка todo-service — это сервис задач (todo list)
папка shorturl-service — это сервис коротких ссылок

в каждой папке лежит:
- main.py — сам код сервиса
- requirements.txt — зависимости (fastapi и uvicorn)
- Dockerfile — чтобы собрать образ

еще в корне есть docker-compose.yml чтобы запустить оба сразу

## как запустить

первый способ, через docker-compose:

docker compose up --build

после этого todo будет на http://localhost:8000 а shorturl на http://localhost:8001

второй способ, вручную:

сначала надо создать тома:

docker volume create todo_data
docker volume create shorturl_data

потом запустить контейнеры:

docker run -d -p 8000:80 -v todo_data:/app/data todo-service
docker run -d -p 8001:80 -v shorturl_data:/app/data shorturl-service

## todo-сервис

что умеет (все начинается с /items):

- POST /items — создать задачу, например {"title": "купить хлеб", "description": "батон"}
- GET /items — показать все задачи
- GET /items/1 — показать одну задачу по номеру
- PUT /items/1 — изменить задачу, можно прислать только то что меняем, например {"completed": true}
- DELETE /items/1 — удалить задачу

пример как создать задачу через curl:

curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"title": "купить хлеб"}'

документация сваггера тут: http://localhost:8000/docs

## shorturl-сервис

что умеет:

- POST /shorten — сделать из длинной ссылки короткую. присылаешь {"url": "https://пример.очень/длинная/ссылка"} и получаешь short_id
- GET /stats/shortid — посмотреть инфу про ссылку (полный url и прочее)
- GET /shortid — если перейти по короткой ссылке то перекинет на полный url

пример:

curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d '{"url": "https://yandex.ru"}'

вернется что-то типа {"short_id": "a1b2c3", ...} и тогда можно проверить:

curl http://localhost:8001/stats/a1b2c3
curl -L http://localhost:8001/a1b2c3

документация: http://localhost:8001/docs

## тесты

у обоих сервисов есть юнит-тесты (файлы test_todo.py и test_shorturl.py). запустить можно так:

cd todo-service && python -m pytest test_todo.py -v
cd shorturl-service && python -m pytest test_shorturl.py -v

ещё настроен gitlab ci (файл .gitlab-ci.yml), поэтому при пуше в gitlab тесты запускаются автоматически

## про данные

оба сервиса хранят все в sqlite. файл базы лежит в /app/data внутри контейнера, а эта папка подключена как именованный том (todo_data и shorturl_data). поэтому если контейнер перезапустить данные не пропадут - проверил локально

## jenkins

в корне лежит Jenkinsfile. это пайплайн который сначала гоняет тесты (если галочка RUN_TESTS включена), потом собирает оба docker-образа и пушит их в docker hub.

еще перед тестами есть стадия статического анализа через ruff (файл настроек ruff.toml). она ищет реальные ошибки в коде (неопределенные переменные, синтаксис и т.п.), а не придирается к стилю. отчет сохраняется в ruff-report.json

чтобы это заработало в jenkins надо:
1. добавить credentials типа username with password с id dockerhub-creds (это логин и пароль от docker hub)
2. на агенте должны быть установлены docker и python3

когда запускаешь job можно задать тег образа (IMAGE_TAG). образы пушатся с тегом latest и еще с номером сборки

еще в пайплайне есть уведомления на почту - после сборки приходит письмо успешно все или нет. адрес задается параметром MAIL_TO, по умолчанию e_nigm@list.ru. для работы почты в самом jenkins должен быть настроен smtp (в Manage Jenkins -> System -> E-mail Notification)

также есть анализ кода через SonarQube (настройки в sonar-project.properties). для этого в jenkins надо:
1. в Manage Jenkins -> System -> SonarQube servers добавить сервер с именем SonarQube (можно поменять параметром SONAR_ENV)
2. в Global Tool Configuration добавить SonarScanner с именем SonarScanner (можно поменять параметром SONAR_SCANNER_TOOL)

стадии называются "SonarQube analysis" и "SonarQube Quality Gate". качество по умолчанию не валит сборку (abortPipeline false), но можно поменять
