import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

# Импорты вашего приложения (замените на свои)
from ..main import app, get_db
from models import Base, Event, YourModel  # Замените на ваши модели


# Настройка тестовой базы данных
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"  # или ваша тестовая БД
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Фикстура для переопределения зависимости get_db
@pytest.fixture
def test_db():
    """Создает тестовую базу данных и очищает после тестов"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(test_db):
    """Создает тестовый клиент с переопределенной зависимостью get_db"""
    def override_get_db():
        try:
            yield test_db
        finally:
            test_db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_events(test_db):
    """Создает тестовые события в базе данных"""
    events = []
    now = datetime.now()
    
    # Создаем 25 событий с разными id (предполагаем, что YourModel - это модель события)
    for i in range(25):
        event = Event(
            id=i + 1,  # или используйте YourModel
            title=f"Event {i + 1}",
            created_at=now + timedelta(seconds=i * 10),
            # Добавьте другие необходимые поля
        )
        test_db.add(event)
        events.append(event)
    
    test_db.commit()
    return events


def test_get_latest_events_default_limit(client, sample_events):
    """Тест получения последних событий с лимитом по умолчанию (20)"""
    response = client.get("/api/events/latest")
    
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что вернулось 20 событий
    assert len(data) == 20
    
    # Проверяем, что события отсортированы по убыванию id
    ids = [event["id"] for event in data]
    assert ids == sorted(ids, reverse=True)
    
    # Проверяем, что вернулись последние 20 событий (id 25...6, если их 25)
    assert ids == list(range(25, 5, -1))  # 25, 24, 23, ..., 6

def test_get_latest_events_custom_limit(client, sample_events):
    """Тест получения последних событий с кастомным лимитом"""
    limit = 10
    response = client.get(f"/api/events/latest?limit={limit}")
    
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что вернулось ровно limit событий
    assert len(data) == limit
    
    # Проверяем сортировку
    ids = [event["id"] for event in data]
    assert ids == sorted(ids, reverse=True)
    
    # Проверяем, что вернулись последние limit событий
    assert ids == list(range(25, 25 - limit, -1))

def test_get_latest_events_limit_more_than_available(client, sample_events):
    """Тест когда лимит больше количества событий в БД"""
    limit = 50
    response = client.get(f"/api/events/latest?limit={limit}")
    
    assert response.status_code == 200
    data = response.json()
    
    # Должны вернуться все доступные события
    assert len(data) == 25
    
    # Проверяем сортировку
    ids = [event["id"] for event in data]
    assert ids == sorted(ids, reverse=True)

def test_get_latest_events_limit_zero(client, sample_events):
    """Тест с лимитом 0 - должен вернуть пустой список"""
    response = client.get("/api/events/latest?limit=0")
    
    assert response.status_code == 200
    data = response.json()
    assert data == []

def test_get_latest_events_limit_negative(client, sample_events):
    """Тест с отрицательным лимитом - должен вернуть ошибку или обработать"""
    response = client.get("/api/events/latest?limit=-5")
    
    # В зависимости от вашей валидации, может быть 422 или 200 с пустым массивом
    assert response.status_code in [200, 422]
    
    if response.status_code == 200:
        data = response.json()
        assert data == []  # или другая логика

def test_get_latest_events_empty_db(client):
    """Тест когда база данных пуста"""
    response = client.get("/api/events/latest")
    
    assert response.status_code == 200
    data = response.json()
    assert data == []

def test_get_latest_events_response_model_structure(client, sample_events):
    """Тест структуры ответа соответствует EventResponse"""
    response = client.get("/api/events/latest?limit=1")
    
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что ответ содержит одно событие
    assert len(data) == 1
    event = data[0]
    
    # Проверяем, что поля соответствуют модели EventResponse
    # (замените на ваши поля)
    assert "id" in event
    assert "title" in event
    assert "created_at" in event
    
    # Проверяем типы данных
    assert isinstance(event["id"], int)
    assert isinstance(event["title"], str)

def test_get_latest_events_with_non_integer_limit(client):
    """Тест с нечисловым значением limit"""
    response = client.get("/api/events/latest?limit=abc")
    
    # Должен вернуть ошибку валидации
    assert response.status_code == 422

@pytest.mark.parametrize("limit, expected_count", [
    (5, 5),
    (15, 15),
    (20, 20),
    (100, 25),  # больше чем есть в БД
])
def test_get_latest_events_parametrized(client, sample_events, limit, expected_count):
    """Параметризованный тест для разных лимитов"""
    response = client.get(f"/api/events/latest?limit={limit}")
    
    assert response.status_code == 200
    data = response.json()
    
    # Количество должно соответствовать ожидаемому
    assert len(data) == expected_count
    
    # Всегда должны быть отсортированы по убыванию id
    if len(data) > 1:
        ids = [event["id"] for event in data]
        assert ids == sorted(ids, reverse=True)

def test_get_latest_events_returns_ordered_by_id_desc(client, sample_events):
    """Убеждаемся, что события возвращаются в правильном порядке"""
    response = client.get("/api/events/latest?limit=10")
    
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что id идут по убыванию
    for i in range(len(data) - 1):
        assert data[i]["id"] > data[i + 1]["id"]

def test_get_latest_events_should_return_events_not_other_objects(client, sample_events):
    """Проверяем, что возвращаются именно события, а не другие объекты"""
    response = client.get("/api/events/latest?limit=5")
    
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что все элементы имеют структуру событий
    for event in data:
        assert "id" in event
        # Добавьте другие проверки для вашей модели