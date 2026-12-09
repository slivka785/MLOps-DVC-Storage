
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
- Docker и Docker Compose V2.
- Python 3.11 или совместимая версия, указанная в конфигурации проекта.
- Доступ к интернету для загрузки Docker-образов и Python-зависимостей.
- Доступ к удалённому хранилищу DVC, если требуется восстановление данных и моделей.

Docker Desktop с WSL 2 можно использовать в Windows. В Linux и macOS подойдут соответствующие версии Docker Engine или Docker Desktop.

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone https://github.com/slivka785/MLOps-DVC-Storage.git
cd MLOps-DVC-Storage
```

### 2. Создание виртуального окружения Python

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

### 3. Установка зависимостей

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

Если проект использует переменные окружения, создайте локальный файл `.env` на основе предоставленного шаблона `.env.example`.

Заполните необходимые значения для локального запуска.

Не публикуйте `.env`, пароли, OAuth JSON, Client Secret и другие секретные данные в GitHub.

### 5. Получение данных и моделей через DVC

Если датасет и обученная модель хранятся в удалённом DVC-хранилище, настройте доступ к нему согласно документации DVC.

После настройки выполните:

```bash
dvc pull
```

Эта команда загружает отслеживаемые DVC файлы из удалённого хранилища.

Если удалённое хранилище недоступно, необходимо восстановить данные другим предусмотренным способом или выполнить соответствующий этап генерации датасета.

### 6. Запуск инфраструктуры

Из корневой директории проекта выполните:

```bash
docker compose up -d --build
```

Проверить состояние контейнеров:

```bash
docker compose ps
```

Просмотреть журналы:

```bash
docker compose logs -f
```

### 7. Запуск ML-пайплайна

При необходимости генерации датасета и повторного обучения выполните предусмотренные проектом этапы DVC:

```bash
dvc repro
```

Для отправки обновлённых DVC-артефактов в удалённое хранилище:

```bash
dvc push
```

### 8. Настройка n8n

Откройте интерфейс n8n и настройте workflow согласно инструкции:

`n8n/SETUP.md`

Активируйте workflow после настройки подключения Kafka, API и PostgreSQL.

### 9. Проверка системы

Проверьте доступность API:

```bash
curl http://localhost:8000/health
```

Для интерактивной проверки API откройте Swagger UI:

http://localhost:8000/docs

При наличии smoke-test скрипта запустите его из корневой директории проекта:

```bash
./05_SMOKE_TEST.sh
```

Для Windows PowerShell:

```powershell
.\05_SMOKE_TEST.ps1
```

Используйте только тот вариант smoke-test, который действительно присутствует в репозитории.

## Интерфейсы

| Сервис | URL |
|---|---|
| n8n | http://localhost:5678 |
| MLflow | http://localhost:5000 |
| FastAPI | http://localhost:8000/docs |
| Kafka UI | http://localhost:8080 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

PostgreSQL: localhost:5432.

Параметры подключения к PostgreSQL и учётные данные Grafana следует проверять в конфигурации Compose и локальном файле окружения.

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

## Остановка проекта

Остановить контейнеры, сохранив volumes:

```bash
docker compose down
```

Для остановки с удалением volumes:

```bash
docker compose down -v
```

**Внимание:** команда `docker compose down -v` удаляет данные volumes, включая данные PostgreSQL, MLflow и n8n.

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

## Авторство

Учебный проект MLOps для демонстрации полного жизненного цикла модели классификации фишинговых сообщений.
