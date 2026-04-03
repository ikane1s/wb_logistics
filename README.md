# WB Logistics Tracker

Код из документа: `https://docs.google.com/document/d/1gyIRM-uLo7cUr9FWAmh9ck12MS9omClV_EQqe-RYXPI/edit?usp=sharing`

## Запуск проекта

1. Установите PostgreSQL и создайте базу данных `wb_logistics`.
2. Создайте виртуальное окружение и установите зависимости:
   - `pip install -r requirements.txt`
3. Настройте `.env` (строка подключения к БД и токен WB).
4. Выполните инициализацию БД:
   - `python init_db.py`
5. Загрузите справочники:
   - `python scripts/load_sizes.py`
   - `python scripts/load_warehouses.py`
6. Добавьте тестовые данные (опционально):
   - `python scripts/add_test_data.py`
7. Запустите сервер:
   - `uvicorn backend.main:app --reload`
8. Откройте:
   - `http://localhost:8000`

## Примечания

- Код является рабочим прототипом. Для production нужно добавить аутентификацию, обработку ошибок, кэширование.
- Интеграция с реальным API Wildberries требует доработки клиента `backend/services/wb_api_client.py`.
- Размеры и склады загружаются вручную, но могут синхронизироваться через API.
