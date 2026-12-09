"""Generate a reproducible, explicitly synthetic Russian message dataset.
No real people, brands, credentials or live domains are used. URLs use reserved .example.
"""
from pathlib import Path
import argparse
import random
import math

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]

PHISH_FAMILIES = [
    ("account", "Уведомление о доступе", "проверьте параметры входа", "account-review.example"),
    ("mail", "Почтовый сервис", "подтвердите адрес для восстановления", "mail-confirm.example"),
    ("pay", "Платёжный отдел", "проверьте статус операции", "payment-status.example"),
    ("delivery", "Служба доставки", "уточните адрес получения", "parcel-update.example"),
    ("hr", "Отдел кадров", "ознакомьтесь с документом", "staff-docs.example"),
    ("cloud", "Облачное хранилище", "восстановите доступ к файлу", "cloud-share.example"),
    ("bank", "Финансовый сервис", "проверьте операцию по карте", "bank-check.example"),
    ("vpn", "ИТ-служба", "обновите параметры подключения", "vpn-access.example"),
    ("meeting", "Организатор встречи", "подтвердите участие", "meeting-invite.example"),
    ("invoice", "Бухгалтерия", "сверьте реквизиты счёта", "invoice-view.example"),
    ("subscription", "Сервис подписки", "проверьте продление услуги", "subscription-help.example"),
    ("portal", "Корпоративный портал", "подтвердите рабочую сессию", "portal-auth.example"),
    ("bonus", "Программа лояльности", "проверьте начисление баллов", "bonus-account.example"),
    ("tax", "Электронный документооборот", "откройте уведомление", "e-docs.example"),
    ("support", "Служба поддержки", "завершите проверку обращения", "support-case.example"),
    ("storage", "Архив документов", "получите доступ к материалам", "secure-archive.example"),
    ("market", "Площадка заказов", "подтвердите возврат средств", "order-refund.example"),
    ("device", "Система безопасности", "проверьте новое устройство", "device-check.example"),
    ("education", "Учебный кабинет", "подтвердите регистрацию", "student-room.example"),
    ("signature", "Сервис электронной подписи", "просмотрите файл на подпись", "sign-docs.example"),
    ("profile", "Сервис профиля", "обновите контактные сведения", "profile-update.example"),
    ("benefit", "Социальный сервис", "проверьте заявление", "benefit-form.example"),
    ("travel", "Сервис бронирования", "подтвердите детали поездки", "trip-confirm.example"),
    ("wifi", "Сетевой администратор", "проверьте настройки сети", "network-check.example"),
    ("license", "Сервис лицензий", "продлите доступ к приложению", "license-renew.example"),
    ("report", "Система отчётности", "просмотрите подготовленный отчёт", "report-center.example"),
    ("crm", "Клиентский портал", "проверьте карточку клиента", "client-record.example"),
    ("insurance", "Страховой кабинет", "уточните сведения полиса", "policy-review.example"),
    ("mobile", "Мобильный оператор", "проверьте настройки номера", "mobile-account.example"),
    ("backup", "Сервис резервного копирования", "восстановите доступ к копии", "backup-restore.example"),
    ("access", "Система контроля доступа", "подтвердите разрешение", "access-pass.example"),
    ("document", "Документ для согласования", "ознакомьтесь с вложением", "doc-preview.example"),
    ("wallet", "Электронный кошелёк", "проверьте состояние счёта", "wallet-check.example"),
    ("security", "Центр безопасности", "завершите проверку профиля", "security-review.example"),
    ("booking", "Сервис бронирования", "подтвердите заказ", "booking-details.example"),
    ("invoice2", "Поставщик услуг", "сверьте электронный счёт", "supplier-bill.example"),
    ("workspace", "Рабочее пространство", "подтвердите приглашение", "workspace-join.example"),
    ("account2", "Служба идентификации", "проверьте сведения учётной записи", "identity-check.example"),
    ("parcel2", "Логистический центр", "уточните получение отправления", "parcel-track.example"),
    ("access2", "Администратор сервиса", "подтвердите действие в профиле", "service-verify.example"),
]
PHISH_PREFIX = ["", "Пожалуйста, ", "Для завершения операции ", "Обратите внимание: ", "Сообщаем, что необходимо "]
PHISH_SUFFIX = ["", " Если вы не выполняли действие, откройте страницу проверки.", " Информация доступна по ссылке.", " Выполните действие сегодня.", " Не пересылайте это сообщение коллегам."]
PHISH_URGENCY = ["", " Срок проверки ограничен.", " Действие ожидает подтверждения.", " Доступ может быть временно ограничен."]

LEGIT_TOPICS = [
("meeting", "Встреча команды перенесена на {time}. Обновлённое приглашение доступно в календаре."),
("maintenance", "Плановое обслуживание {system} состоится {day} с {time} до {end}. Работы могут занять указанное время."),
("hr", "Напоминаем: {event} для сотрудников пройдёт {day}. Подробности опубликованы во внутреннем портале."),
("invoice", "Счёт №{number} за {service} доступен в личном кабинете. Срок оплаты указан в документе."),
("delivery", "Заказ №{number} передан в доставку. Ожидаемая дата получения — {day}. Статус можно посмотреть в приложении."),
("support", "Обращение №{number} зарегистрировано. Специалист ответит в рабочее время; повторно отправлять заявку не нужно."),
("education", "Расписание занятий на {day} опубликовано в учебной системе. Изменения отмечены в календаре курса."),
("security", "В журнале безопасности зарегистрирован вход с нового устройства. Если это были вы, дополнительных действий не требуется."),
("project", "Во вложении протокол встречи и перечень задач. Просьба проверить назначенные сроки до {day}."),
("benefits", "Заявление принято в обработку. Текущий статус отображается в разделе документов личного кабинета."),
("travel", "Бронирование №{number} подтверждено. Маршрут и условия поездки доступны в приложении."),
("subscription", "Подписка продлена до {day}. Квитанция размещена в истории платежей."),
("survey", "Коллеги, просим заполнить короткий опрос до {day}. Участие добровольное, ответы анализируются агрегированно."),
("cloud", "Файл {filename} обновлён владельцем проекта. История изменений доступна в общем рабочем пространстве."),
("it", "Заявка на доступ №{number} согласована руководителем и передана администратору."),
("finance", "Плановый платёж по договору №{number} отражён в выписке. Сумма и дата доступны в банковском приложении."),
("event", "Регистрация на мероприятие завершена. Начало запланировано на {time}; программа опубликована на сайте организации."),
("order", "Заказ №{number} готов к выдаче. Сохраните уведомление до получения; код будет показан в приложении."),
("policy", "Обновлённая редакция внутреннего регламента опубликована в базе знаний. Изменения вступают в силу {day}."),
("team", "Еженедельный статус проекта собран. Документ доступен команде в общей папке; комментарии принимаются до {day}."),
]
DAYS=["понедельник","вторник","среду","четверг","пятницу","субботу","15 декабря","конца недели"]
TIMES=["09:00","10:30","11:15","13:00","14:30","15:45","16:00"]
SYSTEMS=["корпоративного портала","почтового сервиса","системы отчётности","базы знаний","сетевой инфраструктуры"]
EVENTS=["вводный инструктаж","плановая встреча отдела","обучение по охране труда","сбор обратной связи","внутренний вебинар"]
SERVICES=["связь","облачное хранение","техническое обслуживание","доставку","консультационные услуги"]
FILES=["план проекта","протокол встречи","сводный отчёт","график работ","список замечаний"]


def _distribute(total, buckets):
    """Distribute a class count as evenly as possible across family buckets."""
    if total < 0 or buckets <= 0:
        raise ValueError("Counts must be non-negative and buckets must be positive")
    base, remainder = divmod(total, buckets)
    return [base + (1 if i < remainder else 0) for i in range(buckets)]


def _load_config(params_path):
    with params_path.open("r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream) or {}

    model_cfg = config.get("model", {})
    dataset_cfg = config.get("dataset", {})

    required_model = ("dataset_size", "legitimate_count", "phishing_count")
    missing = [key for key in required_model if key not in model_cfg]
    if missing:
        raise ValueError(f"Missing model parameters in params.yaml: {missing}")

    required_dataset = ("generator_seed", "class_ratio", "synthetic")
    missing = [key for key in required_dataset if key not in dataset_cfg]
    if missing:
        raise ValueError(f"Missing dataset parameters in params.yaml: {missing}")

    total = int(model_cfg["dataset_size"])
    legitimate_count = int(model_cfg["legitimate_count"])
    phishing_count = int(model_cfg["phishing_count"])
    seed = int(dataset_cfg["generator_seed"])

    if total <= 0 or legitimate_count < 0 or phishing_count < 0:
        raise ValueError("Dataset size must be positive and class counts non-negative")
    if legitimate_count + phishing_count != total:
        raise ValueError(
            "Inconsistent dataset counts: "
            f"{legitimate_count} + {phishing_count} != {total}"
        )
    if not dataset_cfg["synthetic"]:
        raise ValueError(
            "This generator only creates synthetic data; set dataset.synthetic: true"
        )

    try:
        legitimate_ratio, phishing_ratio = (
            float(part.strip()) for part in str(dataset_cfg["class_ratio"]).split(":")
        )
    except (TypeError, ValueError):
        raise ValueError("dataset.class_ratio must have the form '90:10'") from None

    if legitimate_ratio < 0 or phishing_ratio < 0:
        raise ValueError("Class-ratio components must be non-negative")
    ratio_sum = legitimate_ratio + phishing_ratio
    if ratio_sum <= 0:
        raise ValueError("At least one class-ratio component must be positive")

    configured_phishing_share = phishing_ratio / ratio_sum
    actual_phishing_share = phishing_count / total
    if not math.isclose(
        configured_phishing_share, actual_phishing_share, rel_tol=0, abs_tol=1e-9
    ):
        raise ValueError(
            "class_ratio does not match model counts: "
            f"configured phishing share={configured_phishing_share:.4f}, "
            f"actual phishing share={actual_phishing_share:.4f}"
        )

    return {
        "dataset_size": total,
        "legitimate_count": legitimate_count,
        "phishing_count": phishing_count,
        "seed": seed,
    }


def build(config):
    """Build a reproducible synthetic dataset using params.yaml settings."""
    seed = config["seed"]
    rng = random.Random(seed)
    rows = []

    # Distribute the configured phishing count across the existing phishing families.
    phishing_sizes = _distribute(config["phishing_count"], len(PHISH_FAMILIES))
    for family_idx, ((key, sender, action, domain), family_size) in enumerate(
        zip(PHISH_FAMILIES, phishing_sizes)
    ):
        for variant in range(family_size):
            prefix = PHISH_PREFIX[(family_idx + variant) % len(PHISH_PREFIX)]
            urgency = PHISH_URGENCY[(family_idx * 2 + variant) % len(PHISH_URGENCY)]
            suffix = PHISH_SUFFIX[(family_idx + variant * 2) % len(PHISH_SUFFIX)]

            # Reserved .example domains only; no live domains or real brands.
            url_forms = [
                f"https://{domain}/case/{1000 + family_idx * max(family_size, 1) + variant}",
                f"http://{domain}/review?id={family_idx * max(family_size, 1) + variant}",
                f"{domain}/notice/{variant + 1}",
            ]
            url = url_forms[variant % len(url_forms)] if variant % 5 != 4 else (
                "в приложении, открытом вручную"
            )

            bodies = [
                f"{sender}: {prefix}{action}. Откройте {url}.{urgency}{suffix}",
                f"{prefix}{sender.lower()} сообщает: {action}. Сведения: {url}.{suffix}{urgency}",
                f"{sender}. {action.capitalize()} — {url}. {urgency}{suffix}",
                f"По сообщению от имени «{sender}» требуется действие: {action}. {url}.{suffix}",
                f"{prefix}запрос от «{sender}»: {action}; страница — {url}.{urgency}{suffix}",
            ]
            body = bodies[variant % len(bodies)]
            text = body + f" Код уведомления: {100000 + len(rows)}."
            rows.append({
                "id": f"msg_{len(rows) + 1:04d}",
                "text": text,
                "label": 1,
                "family_id": f"ph_{key}_{family_idx:02d}",
                "source": "synthetic_phishing",
            })

    # Keep 90 logical legitimate-generation buckets and the original topic grouping.
    # family_id remains topic-based, preserving the project's leakage-safe grouping.
    legitimate_sizes = _distribute(config["legitimate_count"], 90)
    for family_idx, family_size in enumerate(legitimate_sizes):
        topic_key, template = LEGIT_TOPICS[family_idx % len(LEGIT_TOPICS)]
        for variant in range(family_size):
            vals = {
                "time": TIMES[(family_idx + variant) % len(TIMES)],
                "end": TIMES[(family_idx + variant + 2) % len(TIMES)],
                "day": DAYS[(family_idx * 3 + variant) % len(DAYS)],
                "system": SYSTEMS[(family_idx + variant) % len(SYSTEMS)],
                "event": EVENTS[(family_idx + variant) % len(EVENTS)],
                "number": str(12000 + family_idx * max(family_size, 1) + variant),
                "service": SERVICES[(family_idx + variant) % len(SERVICES)],
                "filename": FILES[(family_idx + variant) % len(FILES)],
            }
            text = template.format(**vals)
            if variant % 7 == 0:
                text += " Справочная информация: https://account-review.example/help."
            if variant % 9 == 0:
                text = "Важно: " + text
            if variant % 8 == 0:
                text += " Для подтверждения участия используйте обычный вход в рабочую систему."
            if variant % 11 == 0:
                text += " Просьба учесть срок выполнения."
            if variant % 13 == 0:
                text += " При необходимости обратитесь в рабочую поддержку."
            text += f" Код уведомления: {100000 + len(rows)}."
            rows.append({
                "id": f"msg_{len(rows) + 1:04d}",
                "text": text,
                "label": 0,
                "family_id": f"leg_{topic_key}",
                "source": "synthetic_legitimate",
            })

    if len(rows) != config["dataset_size"]:
        raise RuntimeError(
            f"Generated {len(rows)} rows; expected {config['dataset_size']}"
        )

    df = pd.DataFrame(rows)

    # Reject exact duplicates instead of silently removing or relabeling them.
    if df["text"].duplicated().any():
        duplicate_count = int(df["text"].duplicated(keep=False).sum())
        raise ValueError(f"Duplicate texts generated: {duplicate_count}")

    # Use the configured seed for deterministic row ordering.
    rng.shuffle(rows)
    df = pd.DataFrame(rows).reset_index(drop=True)
    df["id"] = [f"msg_{i + 1:04d}" for i in range(len(df))]

    counts = df["label"].value_counts().to_dict()
    expected = {0: config["legitimate_count"], 1: config["phishing_count"]}
    if counts != expected:
        raise RuntimeError(f"Unexpected class distribution: {counts}; expected {expected}")

    return df


def main():
    parser = argparse.ArgumentParser(
        description="Generate a reproducible synthetic Russian message dataset."
    )
    parser.add_argument(
        "--params", default=str(ROOT / "params.yaml"),
        help="Path to the project params.yaml file",
    )
    parser.add_argument(
        "--output", default=str(ROOT / "data" / "messages.csv"),
        help="Output CSV path",
    )
    args = parser.parse_args()

    params_path = Path(args.params)
    if not params_path.is_absolute():
        params_path = ROOT / params_path

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    config = _load_config(params_path)
    df = build(config)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")

    counts = df["label"].value_counts().sort_index().to_dict()
    families = int(df["family_id"].nunique())
    print(
        f"Saved {len(df)} rows to {output_path}; "
        f"counts={counts}; unique_texts={df['text'].nunique()}; "
        f"families={families}; seed={config['seed']}"
    )


if __name__ == "__main__":
    main()
