# Подробная инструкция — Windows 11

## 0. Что потребуется
Windows 11 x64, version 23H2 (build 22631) or later; Docker Desktop с WSL 2 backend; включённая аппаратная виртуализация; Python 3.11 x64; Git for Windows; желательно 8 ГБ RAM и 10–15 ГБ свободного места; интернет для загрузки образов и библиотек.

## 1. WSL 2 и Docker Desktop
Открой PowerShell от имени администратора:
```powershell
wsl --install
wsl --update
wsl --status
wsl --version
```
Перезагрузи ПК, если попросит. Установи Docker Desktop с официального сайта. В Settings → General включи **Use the WSL 2 based engine**. В Settings → Resources → WSL Integration включи интеграцию с установленным дистрибутивом (если используешь его). Проверь:
```powershell
docker version
docker compose version
docker info
```
Docker Engine должен быть запущен.

## 2. Python и Git
Скачай Python 3.11 x64 с python.org, при установке отметь **Add python.exe to PATH**. Установи Git for Windows. Открой новое окно PowerShell:
```powershell
py -3.11 --version
python --version
git --version
```

## 3. Распаковка
Создай `C:\MLOps` и распакуй ZIP в `C:\MLOps\MLOps_Phishing_Detector_Windows11`. Внутри корня должны быть `docker-compose.yml` и `START_PROJECT.ps1`. Не запускай команды из родительской папки.

## 4. Первый запуск
Запусти Docker Desktop и дождись Engine running. Открой PowerShell в корне проекта:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\START_PROJECT.ps1
```
Скрипт создаст `.venv`, установит зависимости, инициализирует Git, запустит PostgreSQL/Kafka/MLflow/n8n/Kafka UI, создаст topic `messages`, дождётся MLflow, выполнит `dvc repro` и `dvc push`, соберёт API и запустит Prometheus/Grafana. Первый запуск может быть долгим из-за скачивания образов и пакетов. Не закрывай окно до сообщения `PROJECT STARTED`.

## 5. Настройка n8n (обязательно один раз)
Открой http://localhost:5678, создай локального владельца, импортируй `n8n/workflow.json`. Создай Kafka credential: Client ID `n8n-phishing`, Brokers `kafka:29092`, SSL/SASL выключены. Назначь его узлу Kafka Trigger. Создай Postgres credential: Host `postgres`, Port `5432`, Database `phishing`, User `phishing`, Password `phishing_demo`, SSL выключен. Назначь его Postgres узлу. Сохрани и опубликуй/активируй workflow. Подробно — `n8n/SETUP.md`.

**Важно:** внутри Docker-сети нельзя указывать localhost для Kafka/Postgres. Используй имена сервисов `kafka` и `postgres`.

## 6. Проверка API и Kafka → n8n → PostgreSQL
```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod -Method Post -Uri http://localhost:8000/predict -ContentType 'application/json' -Body '{"id":"manual-1","text":"Срочно подтвердите пароль по ссылке http://verify.example"}'
.\05_SMOKE_TEST.ps1
```
Проверь успешное выполнение в n8n → Executions и строку в таблице `predictions`.

## 7. MLflow и DVC
В MLflow experiment `phishing-message-classifier` должен появиться запуск `grouped_tfidf_logreg_90_10` с параметрами, метриками (Precision/Recall/F1/F2/PR-AUC/ROC-AUC и др.), confusion matrix и артефактами. В Model Registry — модель `phishing-message-classifier` с версией. Разбиение 60/20/20 выполняется по семействам шаблонов; порог выбирается только на validation. Выполни:
```powershell
.\.venv\Scripts\python.exe -m dvc status
.\.venv\Scripts\python.exe -m dvc push
git status
git log --oneline
```

## 8. Evidently — демонстрация дрейфа
```powershell
.\07_DRIFT_DEMO.ps1
```
Скрипт создаёт 240 current сообщений (72 phishing / 168 legitimate, то есть 30/70 против 10% phishing в reference) с изменённой лексикой и URL, запускает `DataDriftPreset` и сохраняет `reports/drift_report.html` и `reports/drift_summary.json`. Открой HTML. Дрейф признаков — сигнал расследования, но не автоматическое доказательство падения F1; для оценки качества нужны метки и повторный расчёт метрик.

Дополнительные учебные методы можно проверить отдельно: `python src/tune_optuna.py` (Optuna, 20 trials) и `python src/compare_gbc.py` (GradientBoostingClassifier + TruncatedSVD). Эти эксперименты не нужны для первого запуска основного сервиса.

## 9. Grafana и Prometheus
Grafana: http://localhost:3000, логин `admin`, пароль `admin12345`. Dashboard `Phishing MLOps Monitoring` provisioned автоматически. Отправь несколько запросов через API/Kafka, обнови dashboard. Prometheus: http://localhost:9090; метрики API: http://localhost:8000/metrics.

## 10. Сервисы и повторный запуск
- MLflow: http://localhost:5000
- API docs: http://localhost:8000/docs
- Kafka UI: http://localhost:8080
- n8n: http://localhost:5678
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

Остановка без удаления данных: ` .\STOP_PROJECT.ps1 `. Повторный запуск: `docker compose up -d`. Полный сброс: `docker compose down -v` — удалит историю MLflow, PostgreSQL и настройки n8n.

## 11. Диагностика
- Docker Engine недоступен: запусти Docker Desktop, проверь `wsl --status` и `docker info`.
- Порт занят: проверь 3000, 5000, 5432, 5678, 8000, 8080, 9090, 9092.
- API не видит модель: проверь `models/phishing_pipeline.joblib`; повтори обучение после запуска MLflow.
- MLflow не отвечает: `docker compose logs mlflow`.
- Kafka Trigger не получает события: credential должен указывать `kafka:29092`, workflow активен, topic `messages` существует.
- PostgreSQL не пишет: host в n8n credential должен быть `postgres`, а не localhost; проверь `docker compose logs postgres n8n`.
- Общие логи: `docker compose logs --tail 100 <service>`.

## 12. Что сдавать
Репозиторий/архив; пояснительная записка 5–15 страниц; презентация с описанием модели, архитектуры, алгоритмов и реальными скриншотами; короткое видео работы. Не вставляй вымышленные метрики и скриншоты.

## Ограничения
Kafka — одноузловой KRaft для учебного стенда. Исходный CSV — 2 000 синтетических сообщений (90/10), не промышленный набор. Пароли демонстрационные. Для production нужны реальные размеченные данные, TLS, управление секретами, резервное копирование и отказоустойчивость.
