// Jenkins pipeline: сборка Docker-образов и публикация в Docker Hub
// Образы: <DOCKER_USER>/todo-service и <DOCKER_USER>/shorturl-service
//
// Перед первым запуском в Jenkins:
//   1. Добавьте credentials типа "Username with password" с ID = dockerhub-creds
//      (username/password от Docker Hub).
//   2. Убедитесь, что на агенте установлены docker, python3 и есть доступ в интернет.

pipeline {
    agent any

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    parameters {
        string(name: 'IMAGE_TAG', defaultValue: 'latest', description: 'Тег для docker-образов')
        booleanParam(name: 'RUN_TESTS', defaultValue: true, description: 'Запускать юнит-тесты перед сборкой')
        string(name: 'DOCKERHUB_CREDENTIALS_ID', defaultValue: 'dockerhub-creds', description: 'ID credentials в Jenkins (логин/пароль Docker Hub)')
        string(name: 'MAIL_TO', defaultValue: 'e_nigm@list.ru', description: 'Кому отправлять письмо о результате сборки')
        booleanParam(name: 'RUN_SONAR', defaultValue: true, description: 'Запускать анализ SonarQube')
        string(name: 'SONAR_ENV', defaultValue: 'SonarQube', description: 'Имя окружения SonarQube в Jenkins (Manage Jenkins -> System -> SonarQube servers)')
        string(name: 'SONAR_SCANNER_TOOL', defaultValue: 'SonarScanner', description: 'Имя SonarScanner в Global Tool Configuration')
    }

    environment {
        IMAGE_TAG = "${params.IMAGE_TAG}"
        TODO_IMAGE = 'todo-service'
        SHORTURL_IMAGE = 'shorturl-service'
    }

    stages {
        stage('Checkout') {
            steps {
                // явно забираем код из публичного репозитория на GitHub
                git url: 'https://github.com/enigm777/netology-fastapi-project.git',
                    branch: 'main'
            }
        }

        stage('Static analysis (ruff)') {
            steps {
                sh '''
                    set -e
                    python3 -m venv .venv-lint
                    . .venv-lint/bin/activate
                    pip install --upgrade pip
                    pip install ruff
                    # запускаем проверку и сохраняем отчёт в json,
                    # но запоминаем код возврата чтобы упасть если есть реальные ошибки
                    set +e
                    ruff check todo-service shorturl-service --output-format=json > ruff-report.json
                    RUFF_EXIT=$?
                    set -e
                    echo "=== ruff report ==="
                    cat ruff-report.json
                    exit $RUFF_EXIT
                '''
            }
            post {
                always {
                    archiveArtifacts artifacts: 'ruff-report.json', allowEmptyArchive: true
                }
            }
        }

        stage('Run tests') {
            when {
                expression { params.RUN_TESTS }
            }
            steps {
                sh '''
                    set -e
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r todo-service/requirements.txt
                    pip install -r shorturl-service/requirements.txt
                    echo "=== todo-service tests ==="
                    (cd todo-service && python -m pytest test_todo.py -v)
                    echo "=== shorturl-service tests ==="
                    (cd shorturl-service && python -m pytest test_shorturl.py -v)
                '''
            }
        }

        stage('SonarQube analysis') {
            when {
                expression { params.RUN_SONAR }
            }
            steps {
                script {
                    def scannerHome = tool "${params.SONAR_SCANNER_TOOL}"
                    withSonarQubeEnv("${params.SONAR_ENV}") {
                        sh "${scannerHome}/bin/sonar-scanner"
                    }
                }
            }
        }

        stage('SonarQube Quality Gate') {
            when {
                expression { params.RUN_SONAR }
            }
            steps {
                timeout(time: 1, unit: 'HOURS') {
                    // abortPipeline: false — не валим сборку, просто ждём вердикта
                    waitForQualityGate abortPipeline: false
                }
            }
        }

        stage('Build and push Docker images') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: params.DOCKERHUB_CREDENTIALS_ID,
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        set -e

                        echo "Логинимся в Docker Hub как $DOCKER_USER"
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin

                        echo "=== Собираем todo-service ==="
                        docker build \
                          -t "$DOCKER_USER/todo-service:$IMAGE_TAG" \
                          -t "$DOCKER_USER/todo-service:latest" \
                          -t "$DOCKER_USER/todo-service:$BUILD_NUMBER" \
                          ./todo-service

                        echo "=== Собираем shorturl-service ==="
                        docker build \
                          -t "$DOCKER_USER/shorturl-service:$IMAGE_TAG" \
                          -t "$DOCKER_USER/shorturl-service:latest" \
                          -t "$DOCKER_USER/shorturl-service:$BUILD_NUMBER" \
                          ./shorturl-service

                        echo "=== Публикуем todo-service ==="
                        docker push "$DOCKER_USER/todo-service:$IMAGE_TAG"
                        docker push "$DOCKER_USER/todo-service:latest"
                        docker push "$DOCKER_USER/todo-service:$BUILD_NUMBER"

                        echo "=== Публикуем shorturl-service ==="
                        docker push "$DOCKER_USER/shorturl-service:$IMAGE_TAG"
                        docker push "$DOCKER_USER/shorturl-service:latest"
                        docker push "$DOCKER_USER/shorturl-service:$BUILD_NUMBER"

                        echo "Готово. Образы опубликованы в Docker Hub."
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
        }
        success {
            echo "Успех: образы todo-service и shorturl-service отправлены в Docker Hub"
            mail(
                to: params.MAIL_TO,
                subject: "[Jenkins] УСПЕХ: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                body: "Сборка прошла успешно.\n\n" +
                      "Проект: ${env.JOB_NAME}\n" +
                      "Номер сборки: ${env.BUILD_NUMBER}\n" +
                      "Тег образов: ${params.IMAGE_TAG}\n" +
                      "Лог: ${env.BUILD_URL}console\n"
            )
        }
        failure {
            echo "Сборка/публикация не удалась, смотрите лог выше"
            mail(
                to: params.MAIL_TO,
                subject: "[Jenkins] ОШИБКА: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                body: "Сборка завершилась с ошибкой.\n\n" +
                      "Проект: ${env.JOB_NAME}\n" +
                      "Номер сборки: ${env.BUILD_NUMBER}\n" +
                      "Лог: ${env.BUILD_URL}console\n"
            )
        }
    }
}
