# MLOps Phishing Detector — Windows 11

Учебный проект полного жизненного цикла ML-модели для классификации фишинговых сообщений: данные → обучение → регистрация модели → API → Kafka/n8n → журнал → мониторинг → анализ дрейфа.

## Что модернизировано
- Датасет: **2 000 синтетических сообщений**, из них **1 800 legitimate (90%)** и **200 phishing (10%)**. Тексты уникальны; у каждого сообщения есть `family_id` для разделения по семействам шаблонов. Все домены используют зарезервированную зону `.example`; реальные вредоносные ссылки не используются.
- Разделение 60/20/20 на train/validation/test через `StratifiedGroupKFold`: семейства текстов не пересекаются между выборками.
- TF-IDF + Logistic Regression; `GridSearchCV` и группированная кросс-валидация; сравнение `class_weight=None` и `balanced`; порог решения выбирается по F2 только на validation.
- Отчёт включает precision, recall, specificity, F1, F2, PR-AUC, ROC-AUC, balanced accuracy, MCC и confusion matrix. Метрики теста считаются один раз после выбора модели и порога.
- Отдельные учебные примеры `src/tune_optuna.py` (Optuna) и `src/compare_gbc.py` (GradientBoostingClassifier + TruncatedSVD).
- MLflow Tracking + Model Registry; системные метрики; DVC для датасета и результатов обучения.
- FastAPI использует сохранённый порог; Prometheus/Grafana собирают метрики API. Kafka KRaft, Kafka UI, PostgreSQL и n8n реализуют потоковую обработку и журналирование. Evidently сравнивает reference/current для демонстрации дрейфа.

## Состав проекта
- `src/generate_dataset.py` — воспроизводимая генерация 90/10 датасета.
- `src/train.py` — grouped split, GridSearchCV, подбор порога, MLflow и регистрация модели.
- `src/tune_optuna.py` — дополнительная оптимизация гиперпараметров на grouped CV.
- `src/compare_gbc.py` — сравнение с Gradient Boosting (TF-IDF → SVD → GBC).
- `src/api.py` — `/health`, `/predict`, `/version`, `/metrics`.
- `src/producer.py` — отправка сообщения в Kafka.
- `src/make_drift.py`, `src/drift_report.py` — генерация текущей выборки и Evidently-отчёт.
- `dvc.yaml`, `data/messages.csv.dvc`, `.dvc-storage/` — воспроизводимость и версионирование данных/модели.

## Запуск на Windows 11
1. Установить Docker Desktop с WSL 2, Python 3.11 x64 и Git for Windows.
2. Распаковать проект в короткий путь, например `D:\MLOps\MLOps_Phishing_Detector_Windows11`.
3. Открыть PowerShell в корне и выполнить:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\START_PROJECT.ps1
```
4. Настроить workflow в n8n по `n8n/SETUP.md` и активировать его.
5. Проверить систему: ` .\05_SMOKE_TEST.ps1 `.

Подробная инструкция: `docs/ИНСТРУКЦИЯ_Windows_11.docx` и `docs/ИНСТРУКЦИЯ_Windows_11.md`.

## Интерфейсы
| Сервис | URL |
|---|---|
| n8n | http://localhost:5678 |
| MLflow | http://localhost:5000 |
| FastAPI | http://localhost:8000/docs |
| Kafka UI | http://localhost:8080 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin / admin12345) |

PostgreSQL: localhost:5432; база `phishing`, пользователь `phishing`, пароль `phishing_demo`.

## Учебные методы и их применение
- scikit-learn: TF-IDF, LogisticRegression, GridSearchCV, StratifiedGroupKFold, classification metrics; дополнительное сравнение GradientBoostingClassifier и TruncatedSVD.
- Optuna: отдельный grouped-CV сценарий настройки гиперпараметров.
- MLflow: параметры, метрики, артефакты, системные метрики, Model Registry.
- DVC: версия CSV, воспроизводимый stage обучения, модель и отчёты как outputs.
- Docker/Kafka: контейнеризация сервисов и поток сообщений через Kafka KRaft.
- n8n/PostgreSQL: оркестрация Kafka Trigger → API → запись предсказания.
- Prometheus/Grafana: сбор и визуализация метрик API.
- Evidently: отчёт по изменению распределения признаков.

## Ограничения
Датасет полностью синтетический и предназначен для демонстрации инженерного конвейера. Высокие метрики на синтетических данных не доказывают качество на реальных сообщениях. Для защиты следует честно показать происхождение данных, ограничения и результаты тестирования. Дрейф признаков сам по себе не доказывает падение качества — для этого нужна размеченная текущая выборка. Kafka запускается в одноузловом локальном KRaft-режиме. Пароли в Compose демонстрационные и не подходят для production. Первый запуск требует интернета для загрузки Docker-образов и Python-пакетов.

## Остановка и сброс
` .\STOP_PROJECT.ps1 ` останавливает контейнеры, сохраняя volumes. Полный сброс данных: `docker compose down -v` (удалит данные PostgreSQL, MLflow и n8n).
