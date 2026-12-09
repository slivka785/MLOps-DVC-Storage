# Настройка n8n (один раз)

1. Открой http://localhost:5678 и создай локального владельца.
2. Выбери Import from File и импортируй `n8n/workflow.json`.
3. Создай credential типа **Kafka**: Client ID `n8n-phishing`, Brokers `kafka:29092`, SSL выключен, SASL выключен.
4. В узле **Kafka Trigger** выбери созданный Kafka credential. Topic `messages`, Group ID `n8n-phishing-v2`.
5. Создай credential типа **Postgres**: Host `postgres`, Port `5432`, Database `phishing`, User `phishing`, Password `phishing_demo`, SSL выключен.
6. В узле **Save prediction to PostgreSQL** выбери этот credential.
7. Сохрани и опубликуй/активируй workflow.
8. Отправь тест: `python src/producer.py --text "Срочно подтвердите пароль по ссылке http://verify.example"`.
9. Убедись, что в Executions есть успешный запуск, затем проверь БД:

```powershell
docker compose exec postgres psql -U phishing -d phishing -c "SELECT message_id,predicted_class,phishing_probability,created_at FROM predictions ORDER BY id DESC LIMIT 5;"
```

**Важно:** для сервисов внутри Docker-сети используй имена `kafka` и `postgres`, а не `localhost`. Если после импорта credential не выбран, открой соответствующий узел и назначь его вручную.
