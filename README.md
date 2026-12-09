
# MLOps Phishing Detector

Учебный проект полного жизненного цикла ML-модели для классификации фишинговых сообщений: данные → обучение → регистрация модели → API → Kafka/n8n → журналирование → мониторинг → анализ дрейфа.

## Основные возможности

- Датасет: **2 000 синтетических сообщений**: 1 800 legitimate (90%) и 200 phishing (10%). Тексты уникальны; у каждого сообщения есть `family_id` для разделения по семействам шаблонов. Все домены используют зарезервированную зону `.example`; реальные вредоносные ссылки не используются.
- Разделение 60/20/20 на train/validation/test через `StratifiedGroupKFold`: семейства текстов не пересекаются между выборками.
- TF-IDF + Logistic Regression, `GridSearchCV`, группированная кросс-валидация и сравнение `class_weight=None` и `balanced`.
- Выбор порога классификации по F2 только на validation.
- Отчёт включает precision, recall, specificity, F1, F2, PR-AUC, ROC-AUC, balanced accuracy, MCC и confusion matrix. Метрики test рассчитываются один раз после выбора модели и порога.
- Дополнительные учебные сценарии: Optuna и GradientBoostingClassifier + TruncatedSVD.
- MLflow Tracking и Model Registry.
- DVC для версионирования датасета и результатов обучения.
- FastAPI для получения предсказаний.
- Kafka KRaft, Kafka UI, PostgreSQL и n8n для потоковой обработки и журналирования.
- Prometheus и Grafana для мониторинга API.
- Evidently для анализа дрейфа данных.

## Структура проекта

- `src/generate_dataset.py` — воспроизводимая генерация датасета 90/10.
- `src/train.py` — разделение данных, GridSearchCV, подбор порога, MLflow и регистрация модели.
- `src/tune_optuna.py` — дополнительная оптимизация гиперпараметров на grouped CV.
- `src/compare_gbc.py` — сравнение с Gradient Boosting.
- `src/api.py` — API: `/health`, `/predict`, `/version`, `/metrics`.
- `src/producer.py` — отправка сообщений в Kafka.
- `src/make_drift.py`, `src/drift_report.py` — генерация текущей выборки и Evidently-отчёт.
- `dvc.yaml`, `dvc.lock` — описание и фиксация конвейера DVC.
- `data/messages.csv.dvc` — указатель на версионируемый датасет.

## Требования

Для запуска проекта необходимы:

- Git.
- Docker Desktop и Docker Compose V2 (Windows) либо Docker Engine с Docker Compose V2 (Linux).
- Python 3.11 или совместимая версия, указанная в конфигурации проекта.
- Доступ к интернету для загрузки Docker-образов и Python-зависимостей.
- Доступ к DVC-хранилищу Google Drive для получения датасета и готовых артефактов.

Docker Desktop с WSL 2 можно использовать в Windows. В Linux и macOS подойдут соответствующие версии Docker Engine или Docker Desktop.

## Установка и запуск проекта

Инструкция предназначена для запуска уже подготовленного проекта на другом компьютере. Повторное обучение модели и генерация датасета для обычной проверки не требуются.

### Шаг 1. Скачать исходный код проекта

Установить Git, затем открыть терминал и выполнить:

```bash
git clone https://github.com/slivka785/MLOps-DVC-Storage.git
cd MLOps-DVC-Storage
```

После клонирования все дальнейшие команды необходимо выполнять из корневой директории проекта.

### Шаг 2. Установить Python-зависимости и DVC

Создать виртуальное окружение.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Установить зависимости проекта:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Установить DVC с поддержкой Google Drive:

```bash
pip install "dvc[gdrive]"
```

Проверить установку:

```bash
dvc --version
```

### Шаг 3. Получить доступ к DVC-хранилищу

Датасет и готовые ML-артефакты хранятся отдельно от исходного кода в Google Drive с использованием DVC.

Папка DVC-хранилища:

https://drive.google.com/drive/folders/1bl0eWsiHHkFt9g7q22FwQjWMMFzWDm2s

Для просмотра папки предоставлен доступ по ссылке. Однако для скачивания файлов через DVC дополнительно требуется OAuth-авторизация Google Drive.

Для авторизации необходимо получить у автора проекта OAuth Client ID и Client Secret безопасным способом. Эти данные не публикуются в GitHub и не должны передаваться третьим лицам.

После получения данных авторизации настроить локальную конфигурацию DVC:

```bash
dvc remote modify --local gdrive gdrive_client_id YOUR_CLIENT_ID
dvc remote modify --local gdrive gdrive_client_secret YOUR_CLIENT_SECRET
```

Вместо `YOUR_CLIENT_ID` и `YOUR_CLIENT_SECRET` подставить полученные значения.

Параметры записываются в локальную конфигурацию DVC и не должны добавляться в Git.

Если Google OAuth-приложение находится в режиме тестирования, Google-аккаунт пользователя, выполняющего авторизацию, должен быть добавлен автором проекта в список тестовых пользователей OAuth-приложения.

### Шаг 4. Скачать готовые данные и модель

После настройки авторизации выполнить:

```bash
dvc pull
```

Команда загружает файлы, отслеживаемые DVC, из удалённого Google Drive-хранилища.

После успешной загрузки должны быть доступны необходимые артефакты проекта, в том числе:

- `data/messages.csv` — датасет;
- `models/phishing_pipeline.joblib` — обученная модель;
- `models/decision_threshold.json` — выбранный порог классификации;
- отчёты и другие выходные файлы, описанные в DVC pipeline.

Проверить состояние DVC:

```bash
dvc status
```

Проверить наличие файла модели:

**Windows PowerShell:**

```powershell
Test-Path .\models\phishing_pipeline.joblib
```

**Linux / macOS:**

```bash
test -f models/phishing_pipeline.joblib && echo "Model found"
```

Если команда проверки показывает наличие модели, можно переходить к запуску инфраструктуры.

**Важно:** для обычной проверки проекта не нужно запускать `dvc repro`, `src/train.py` или `src/generate_dataset.py`. Эти команды предназначены для повторного выполнения этапов подготовки данных и обучения.

### Шаг 5. Настроить переменные окружения

Если в репозитории имеется файл `.env.example`, создать на его основе локальный `.env`.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Заполнить необходимые значения в `.env` согласно конфигурации проекта.

Если шаблон `.env.example` отсутствует, проверить инструкции и переменные окружения в `docker-compose.yml` или `compose.yaml`.

Не публиковать `.env`, пароли, OAuth JSON, Client Secret и другие секретные данные в GitHub.

### Шаг 6. Запустить инфраструктуру

Убедиться, что Docker запущен.

Из корневой директории проекта выполнить:

```bash
docker compose up -d --build
```

Команда собирает необходимые образы и запускает сервисы в контейнерах.

Проверить состояние контейнеров:

```bash
docker compose ps
```

Просмотреть журналы:

```bash
docker compose logs -f
```

Если какой-либо сервис не запускается, проверить его журнал:

```bash
docker compose logs имя_сервиса
```

### Шаг 7. Проверить работу API

Открыть Swagger UI:

http://localhost:8000/docs

Проверить состояние API:

```bash
curl http://localhost:8000/health
```

API предоставляет следующие endpoints:

- `/health` — проверка доступности сервиса;
- `/predict` — получение предсказания;
- `/version` — информация о версии модели;
- `/metrics` — метрики для Prometheus.

### Шаг 8. Проверить остальные интерфейсы

После успешного запуска Docker Compose интерфейсы доступны локально на компьютере пользователя.

| Сервис | URL |
|---|---|
| FastAPI | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |
| n8n | http://localhost:5678 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

PostgreSQL доступен на порту `5432`.

Параметры подключения к PostgreSQL и учётные данные Grafana следует проверять в конфигурации Compose и локальном файле окружения.

**Примечание:** адрес `localhost` указывает на компьютер, на котором запущен проект. Поэтому при запуске на другом компьютере преподаватель открывает эти же адреса в своём браузере и получает доступ к собственным локальным сервисам.

### Шаг 9. Настроить n8n

Открыть:

http://localhost:5678

Настроить workflow согласно инструкции:

`n8n/SETUP.md`

Проверить подключения Kafka, API и PostgreSQL. После настройки активировать workflow.

### Шаг 10. Завершение работы

Остановить контейнеры, сохранив volumes:

```bash
docker compose down
```

Для остановки с удалением volumes:

```bash
docker compose down -v
```

**Внимание:** команда `docker compose down -v` удаляет данные Docker volumes, включая данные PostgreSQL, MLflow и n8n.

## Используемые технологии

| Технология | Назначение |
|---|---|
| Python | Основной язык проекта |
| scikit-learn | TF-IDF, Logistic Regression, GridSearchCV, метрики |
| Optuna | Оптимизация гиперпараметров |
| MLflow | Tracking и Model Registry |
| DVC | Версионирование данных и результатов |
| FastAPI | REST API модели |
| Docker Compose | Управление инфраструктурой |
| Apache Kafka | Потоковая передача сообщений |
| n8n | Оркестрация workflow |
| PostgreSQL | Журналирование предсказаний |
| Prometheus | Сбор метрик |
| Grafana | Визуализация мониторинга |
| Evidently | Анализ дрейфа данных |

## Учебные методы и их применение

- **scikit-learn:** TF-IDF, LogisticRegression, GridSearchCV, StratifiedGroupKFold и метрики классификации.
- **Optuna:** дополнительный grouped-CV сценарий настройки гиперпараметров.
- **MLflow:** параметры, метрики, артефакты, системные метрики и Model Registry.
- **DVC:** версионирование датасета, воспроизводимый pipeline обучения, модели и отчётов.
- **Docker/Kafka:** контейнеризация сервисов и потоковая обработка сообщений в Kafka KRaft.
- **n8n/PostgreSQL:** оркестрация Kafka Trigger → API → запись предсказания.
- **Prometheus/Grafana:** мониторинг и визуализация метрик API.
- **Evidently:** сравнение reference/current для демонстрации дрейфа.

## Ограничения проекта

- Датасет полностью синтетический и предназначен для демонстрации инженерного ML-конвейера.
- Высокие метрики на синтетических данных не доказывают качество модели на реальных сообщениях.
- Дрейф признаков сам по себе не доказывает падение качества модели: для этого необходима размеченная текущая выборка.
- Kafka запускается в одноузловом локальном KRaft-режиме.
- Пароли в демонстрационной конфигурации не подходят для production.
- Для первого запуска требуется интернет.
- Доступность DVC-артефактов зависит от настроенного удалённого хранилища.

## Документация

Дополнительные инструкции:

- `docs/` — техническая документация проекта.
- `n8n/SETUP.md` — настройка workflow.
- `dvc.yaml` — описание конвейера DVC.


Учебный проект MLOps для демонстрации полного жизненного цикла модели классификации фишинговых сообщений.
