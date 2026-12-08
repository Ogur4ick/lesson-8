def notify_user(email: str, text: str) -> None:
    raise ConnectionError(f"Внешний вызов уведомлений недоступен: {email} ({text})")