"""
Tests for Cache Manager
"""

import pytest
import json
from unittest.mock import MagicMock, patch


class TestCacheManager:
    """Test cases for CacheManager class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('cache.cache_manager.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def cache(self, mock_redis):
        """Create CacheManager instance with mocked Redis."""
        from cache.cache_manager import CacheManager
        return CacheManager(prefix="test_cache")

    def test_make_key(self, cache):
        """Test key generation with prefix."""
        key = cache._make_key("my_key")
        assert key == "test_cache:my_key"

    def test_set_value(self, cache, mock_redis):
        """Test setting a value in cache."""
        mock_redis.setex.return_value = True

        result = cache.set("key", {"data": "value"}, ttl=60)

        assert result is True
        mock_redis.setex.assert_called_once()
        call_args = mock_redis.setex.call_args
        assert call_args[0][0] == "test_cache:key"
        assert call_args[0][1] == 60
        assert json.loads(call_args[0][2]) == {"data": "value"}

    def test_get_value(self, cache, mock_redis):
        """Test getting a value from cache."""
        mock_redis.get.return_value = b'{"data": "value"}'

        result = cache.get("key")

        assert result == {"data": "value"}
        mock_redis.get.assert_called_once_with("test_cache:key")

    def test_get_missing_value(self, cache, mock_redis):
        """Test getting a nonexistent value returns None."""
        mock_redis.get.return_value = None

        result = cache.get("missing_key")

        assert result is None

    def test_delete_value(self, cache, mock_redis):
        """Test deleting a value from cache."""
        mock_redis.delete.return_value = 1

        result = cache.delete("key")

        assert result is True
        mock_redis.delete.assert_called_once_with("test_cache:key")

    def test_exists(self, cache, mock_redis):
        """Test checking if key exists."""
        mock_redis.exists.return_value = 1

        result = cache.exists("key")

        assert result is True

    def test_get_or_set_cached(self, cache, mock_redis):
        """Test get_or_set with cached value."""
        mock_redis.get.return_value = b'{"cached": true}'

        def expensive_func():
            return {"computed": True}

        result = cache.get_or_set("key", expensive_func)

        assert result == {"cached": True}
        # setex should not be called since value was cached
        mock_redis.setex.assert_not_called()

    def test_get_or_set_not_cached(self, cache, mock_redis):
        """Test get_or_set without cached value."""
        mock_redis.get.return_value = None
        mock_redis.setex.return_value = True

        computed_value = {"computed": True}
        def expensive_func():
            return computed_value

        result = cache.get_or_set("key", expensive_func, ttl=120)

        assert result == computed_value
        mock_redis.setex.assert_called_once()

    def test_increment(self, cache, mock_redis):
        """Test incrementing a cached counter."""
        mock_redis.incrby.return_value = 5

        result = cache.increment("counter", 2)

        assert result == 5
        mock_redis.incrby.assert_called_once_with("test_cache:counter", 2)


class TestCachedDecorator:
    """Test cases for @cached decorator."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('cache.cache_manager.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    def test_cached_decorator_miss(self, mock_redis):
        """Test decorated function on cache miss."""
        from cache.cache_manager import cached

        mock_redis.get.return_value = None
        mock_redis.setex.return_value = True

        call_count = 0

        @cached(ttl=60, prefix="test")
        def my_func(x, y):
            nonlocal call_count
            call_count += 1
            return x + y

        result = my_func(1, 2)

        assert result == 3
        assert call_count == 1
        mock_redis.setex.assert_called_once()

    def test_cached_decorator_hit(self, mock_redis):
        """Test decorated function on cache hit."""
        from cache.cache_manager import cached

        mock_redis.get.return_value = b'42'

        call_count = 0

        @cached(ttl=60, prefix="test")
        def my_func(x, y):
            nonlocal call_count
            call_count += 1
            return x + y

        result = my_func(1, 2)

        assert result == 42  # From cache
        assert call_count == 0  # Function not called

    def test_cache_key_generation(self, mock_redis):
        """Test that different arguments generate different cache keys."""
        from cache.cache_manager import _generate_cache_key

        def my_func(x, y):
            return x + y

        key1 = _generate_cache_key(my_func, (1, 2), {})
        key2 = _generate_cache_key(my_func, (3, 4), {})
        key3 = _generate_cache_key(my_func, (1, 2), {})

        assert key1 != key2
        assert key1 == key3  # Same args = same key

    def test_cache_clear(self, mock_redis):
        """Test cache_clear method on decorated function."""
        from cache.cache_manager import cached

        mock_redis.get.return_value = None
        mock_redis.setex.return_value = True
        mock_redis.scan_iter.return_value = []
        mock_redis.delete.return_value = 0

        @cached(ttl=60, prefix="test")
        def my_func():
            return "value"

        # Call the cache_clear method
        my_func.cache_clear()

        # scan_iter should be called to find keys to delete
        mock_redis.scan_iter.assert_called()

