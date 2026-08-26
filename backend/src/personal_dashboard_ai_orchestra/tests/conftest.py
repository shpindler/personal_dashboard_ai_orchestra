from dotenv import load_dotenv
import pytest
from unittest.mock import Mock, MagicMock, patch
from fastapi.testclient import TestClient
from ..main import app

# Загружаем .env файл перед всеми тестами
load_dotenv()

@pytest.fixture
def mock_db_session():
    """Создает мок сессии БД"""
    mock_session = Mock()
    
    # Мокаем query
    mock_query = Mock()
    mock_session.query.return_value = mock_query
    mock_query.order_by.return_value = mock_query
    mock_query.limit.return_value = mock_query
    
    return mock_session, mock_query


@pytest.fixture
def db_client(mock_db_session):
    """Клиент с переопределенной зависимостью get_db"""
    mock_session, _ = mock_db_session
    
    def override_get_db():
        yield mock_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()