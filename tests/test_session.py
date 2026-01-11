"""
Tests for Session Manager
"""

import pytest
import json
import time
from unittest.mock import MagicMock, patch


class TestSessionManager:
    """Test cases for SessionManager class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('utils.session_manager.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def manager(self, mock_redis):
        """Create SessionManager instance with mocked Redis."""
        from utils.session_manager import SessionManager
        return SessionManager(prefix="test_session")

    def test_create_session(self, manager, mock_redis):
        """Test creating a new session."""
        mock_redis.setex.return_value = True

        session_id = manager.create(
            user_id="user:123",
            data={"role": "admin"},
            ttl=3600
        )

        assert len(session_id) == 64  # 32 bytes = 64 hex chars
        mock_redis.setex.assert_called_once()

        # Verify the data structure
        call_args = mock_redis.setex.call_args
        stored_data = json.loads(call_args[0][2])
        assert stored_data["user_id"] == "user:123"
        assert stored_data["data"]["role"] == "admin"
        assert "created_at" in stored_data

    def test_get_session(self, manager, mock_redis):
        """Test getting session data."""
        session_data = {
            "user_id": "user:123",
            "created_at": time.time(),
            "data": {"role": "user"}
        }
        mock_redis.get.return_value = json.dumps(session_data).encode()

        result = manager.get("test_session_id")

        assert result["user_id"] == "user:123"
        assert result["data"]["role"] == "user"

    def test_get_nonexistent_session(self, manager, mock_redis):
        """Test getting a nonexistent session."""
        mock_redis.get.return_value = None

        result = manager.get("nonexistent_id")

        assert result is None

    def test_get_user_id(self, manager, mock_redis):
        """Test getting user ID from session."""
        session_data = {"user_id": "user:456", "data": {}}
        mock_redis.get.return_value = json.dumps(session_data).encode()

        user_id = manager.get_user_id("session_id")

        assert user_id == "user:456"

    def test_update_session(self, manager, mock_redis):
        """Test updating session data."""
        existing_data = {
            "user_id": "user:123",
            "created_at": time.time(),
            "last_activity": time.time(),
            "data": {"key1": "value1"}
        }
        mock_redis.get.return_value = json.dumps(existing_data).encode()
        mock_redis.ttl.return_value = 3000
        mock_redis.setex.return_value = True

        result = manager.update("session_id", {"key2": "value2"})

        assert result is True

        # Verify merged data
        call_args = mock_redis.setex.call_args
        updated_data = json.loads(call_args[0][2])
        assert updated_data["data"]["key1"] == "value1"
        assert updated_data["data"]["key2"] == "value2"

    def test_touch_session(self, manager, mock_redis):
        """Test refreshing session TTL."""
        mock_redis.exists.return_value = True
        mock_redis.expire.return_value = True

        result = manager.touch("session_id", ttl=7200)

        assert result is True
        mock_redis.expire.assert_called_once()

    def test_destroy_session(self, manager, mock_redis):
        """Test destroying a session."""
        mock_redis.delete.return_value = 1

        result = manager.destroy("session_id")

        assert result is True
        mock_redis.delete.assert_called_once_with("test_session:session_id")

    def test_exists(self, manager, mock_redis):
        """Test checking if session exists."""
        mock_redis.exists.return_value = 1

        result = manager.exists("session_id")

        assert result is True

    def test_get_ttl(self, manager, mock_redis):
        """Test getting session TTL."""
        mock_redis.ttl.return_value = 1800

        result = manager.get_ttl("session_id")

        assert result == 1800

    def test_set_data(self, manager, mock_redis):
        """Test setting a single data key."""
        existing_data = {
            "user_id": "user:123",
            "created_at": time.time(),
            "last_activity": time.time(),
            "data": {}
        }
        mock_redis.get.return_value = json.dumps(existing_data).encode()
        mock_redis.setex.return_value = True

        result = manager.set_data("session_id", "theme", "dark")

        assert result is True

    def test_get_data(self, manager, mock_redis):
        """Test getting a single data key."""
        session_data = {
            "user_id": "user:123",
            "data": {"theme": "dark", "lang": "en"}
        }
        mock_redis.get.return_value = json.dumps(session_data).encode()

        result = manager.get_data("session_id", "theme")

        assert result == "dark"

    def test_get_data_with_default(self, manager, mock_redis):
        """Test getting nonexistent data key with default."""
        session_data = {"user_id": "user:123", "data": {}}
        mock_redis.get.return_value = json.dumps(session_data).encode()

        result = manager.get_data("session_id", "missing_key", default="default")

        assert result == "default"

    def test_session_id_is_secure(self, manager):
        """Test that session IDs are cryptographically random."""
        with patch.object(manager, 'redis'):
            manager.redis.setex.return_value = True

            ids = set()
            for _ in range(100):
                session_id = manager._generate_session_id()
                ids.add(session_id)

            # All IDs should be unique
            assert len(ids) == 100

            # All IDs should be 64 chars (32 bytes hex)
            for session_id in ids:
                assert len(session_id) == 64

