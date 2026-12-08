# Домашнее задание №8. Тестирование сервиса заказов на pytest

## Запуск тестов

```bash
# Быстрые unit-тесты без БД
pytest -m "not integration"

# Параллельный запуск unit-тестов
pytest -n 4 -m "not integration"

# Полный прогон с отдельной тестовой БД PostgreSQL
export TEST_DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/orders_test"
pytest
```

---

## 1. Покрытие доменной логики

Команда:
```bash
pytest --cov=app.service --cov-report=term-missing
```

Вывод:
```text
Name             Stmts   Miss  Cover   Missing
----------------------------------------------
app/service.py      33      5    85%   52-57
----------------------------------------------
TOTAL               33      5    85%
```

**Интерпретация непокрытых строк:**
Вся логика `create_order` и `checkout_order` покрыта на 100%. Непокрытые строки `52–57` относятся к ветке успешной отмены существующего заказа в `cancel_order` — это не недостижимый код, а пропущенный сценарий вспомогательной функции, для которой в рамках задания проверялась ветка с ошибкой и откатом транзакции.

---

## 2. Изоляция транзакций (`create_savepoint`)

- **Проблема на базовой фикстуре:** при привязке `Session(bind=connection)` без savepoint вызов `session.commit()` в `checkout_order` фиксирует только внутреннюю транзакцию сессии, оставляя внешнюю транзакцию `connection.begin()` активной. Но вызов `session.rollback()` в `cancel_order` откатывает саму внешнюю транзакцию соединения: `session.get_bind().in_transaction()` возвращает `False`, а при уборке фикстуры возникает `SAWarning: transaction already deassociated from connection`.
- **Исправление:** сессия создаётся с `join_transaction_mode="create_savepoint"`. Теперь `rollback()` откатывает только `SAVEPOINT`, а внешняя транзакция остаётся активной до конца теста и корректно откатывается фикстурой.

---

## 3. Зависимость тестов от порядка (`test_leak.py`)

В исходном `test_leak.py` второй тест использовал общее изменяемое состояние, созданное первым тестом. При одиночном запуске или параллельном прогоне `pytest -n 4 -m "not integration"` тест падал. После переписывания оба теста сами создают пользователя и репозитории — параллельный прогон проходит стабильно.

---

## 4. Мутационное тестирование (`mutmut`)

Прогон выполнялся по `app/service.py` (unit-тесты).

- **До:** `61/61 — killed: 27, survived: 4, no tests: 30`
  Выжившие мутанты в `create_order`: `mutmut_5`, `mutmut_6`, `mutmut_12`, `mutmut_17` (мутации текстов исключений и граничных сравнений при нестрогой проверке `match` в `pytest.raises`).
- **После:** `61/61 — killed: 31, survived: 0, no tests: 30`
  Добавлены точные проверки `match=r"^...$"` для всех исключений и явные проверки граничных условий (`amount == Decimal("0.00")`, `amount == balance`, `amount == balance + Decimal("0.01")`). Все 4 выживших мутанта в `create_order` закрыты.

---

## 5. Property-based тест (Hypothesis)

В `tests/test_properties.py` проверено свойство: для любых `balance >= 0.01` и `amount > balance` (2 знака после запятой, без `NaN`/`Infinity`) вызов `create_order` всегда поднимает `ValueError`, не меняет баланс пользователя и не добавляет заказ. Контрпримеров не найдено.