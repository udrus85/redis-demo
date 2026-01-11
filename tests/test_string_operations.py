"""
Tests for String Operations
"""

import pytest
from unittest.mock import MagicMock, patch


class TestStringOperations:
    """Test cases for StringOperations class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('crud.string_operations.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def ops(self, mock_redis):
        """Create StringOperations instance with mocked Redis."""
        from crud.string_operations import StringOperations
        return StringOperations()

    def test_set_value(self, ops, mock_redis):
        """Test setting a value."""
        mock_redis.set.return_value = True

        result = ops.set("test_key", "test_value")

        assert result is True
        mock_redis.set.assert_called_once()

    def test_set_with_ttl(self, ops, mock_redis):
        """Test setting a value with TTL."""
        mock_redis.set.return_value = True

        result = ops.set("test_key", "test_value", ttl=3600)

        assert result is True
        mock_redis.set.assert_called_with(
            "test_key", "test_value", ex=3600, nx=False, xx=False
        )

    def test_get_value(self, ops, mock_redis):
        """Test getting a value."""
        mock_redis.get.return_value = b"test_value"

        result = ops.get("test_key")

        assert result == "test_value"
        mock_redis.get.assert_called_once_with("test_key")

    def test_get_nonexistent_key(self, ops, mock_redis):
        """Test getting a nonexistent key returns default."""
        mock_redis.get.return_value = None

        result = ops.get("nonexistent", default="default_value")

        assert result == "default_value"

    def test_delete_single_key(self, ops, mock_redis):
        """Test deleting a single key."""
        mock_redis.delete.return_value = 1

        result = ops.delete("key1")

        assert result == 1
        mock_redis.delete.assert_called_once_with("key1")

    def test_delete_multiple_keys(self, ops, mock_redis):
        """Test deleting multiple keys."""
        mock_redis.delete.return_value = 3

        result = ops.delete("key1", "key2", "key3")

        assert result == 3

    def test_exists(self, ops, mock_redis):
        """Test checking if key exists."""
        mock_redis.exists.return_value = 1

        result = ops.exists("existing_key")

        assert result is True

    def test_not_exists(self, ops, mock_redis):
        """Test checking nonexistent key."""
        mock_redis.exists.return_value = 0

        result = ops.exists("nonexistent_key")

        assert result is False

    def test_increment(self, ops, mock_redis):
        """Test incrementing a value."""
        mock_redis.incr.return_value = 11

        result = ops.increment("counter")

        assert result == 11
        mock_redis.incr.assert_called_once_with("counter")

    def test_increment_by_amount(self, ops, mock_redis):
        """Test incrementing by specific amount."""
        mock_redis.incrby.return_value = 15

        result = ops.increment("counter", 5)

        assert result == 15
        mock_redis.incrby.assert_called_once_with("counter", 5)

    def test_decrement(self, ops, mock_redis):
        """Test decrementing a value."""
        mock_redis.decr.return_value = 9

        result = ops.decrement("counter")

        assert result == 9

    def test_update_existing_key(self, ops, mock_redis):
        """Test updating an existing key."""
        mock_redis.set.return_value = True

        result = ops.update("existing_key", "new_value")

        assert result is True
        # Should use xx=True
        mock_redis.set.assert_called_with(
            "existing_key", "new_value", ex=None, nx=False, xx=True
        )

    def test_get_ttl(self, ops, mock_redis):
        """Test getting TTL of a key."""
        mock_redis.ttl.return_value = 3600

        result = ops.get_ttl("key_with_ttl")

        assert result == 3600

    def test_set_ttl(self, ops, mock_redis):
        """Test setting TTL on existing key."""
        mock_redis.expire.return_value = True

        result = ops.set_ttl("key", 7200)

        assert result is True
        mock_redis.expire.assert_called_once_with("key", 7200)

    def test_append(self, ops, mock_redis):
        """Test appending to a string."""
        mock_redis.append.return_value = 15

        result = ops.append("message", " world")

        assert result == 15
        mock_redis.append.assert_called_once_with("message", " world")


class TestConvenienceFunctions:
    """Test convenience functions."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('crud.string_operations.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    def test_set_value_function(self, mock_redis):
        """Test set_value convenience function."""
        from crud.string_operations import set_value
        mock_redis.set.return_value = True

        result = set_value("key", "value")

        assert result is True

    def test_get_value_function(self, mock_redis):
        """Test get_value convenience function."""
        from crud.string_operations import get_value
        mock_redis.get.return_value = b"value"

        result = get_value("key")

        assert result == "value"

    def test_delete_value_function(self, mock_redis):
        """Test delete_value convenience function."""
        from crud.string_operations import delete_value
        mock_redis.delete.return_value = 1

        result = delete_value("key")

        assert result == 1

