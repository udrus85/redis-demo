"""
Tests for Rate Limiter
"""

import pytest
import time
from unittest.mock import MagicMock, patch


class TestRateLimiter:
    """Test cases for RateLimiter class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('utils.rate_limiter.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def limiter(self, mock_redis):
        """Create RateLimiter instance with mocked Redis."""
        from utils.rate_limiter import RateLimiter
        return RateLimiter(prefix="test_ratelimit")

    def test_make_key(self, limiter):
        """Test key generation."""
        key = limiter._make_key("user:123", "api")
        assert key == "test_ratelimit:api:user:123"

    def test_is_allowed_under_limit(self, limiter, mock_redis):
        """Test that requests under limit are allowed."""
        # Setup mock pipeline
        mock_pipe = MagicMock()
        mock_redis.pipeline.return_value = mock_pipe
        mock_pipe.execute.return_value = [None, 3]  # 3 requests in window
        mock_redis.zadd.return_value = 1
        mock_redis.expire.return_value = True

        allowed, info = limiter.is_allowed(
            identifier="user:123",
            action="api",
            max_requests=10,
            window_seconds=60
        )

        assert allowed is True
        assert info["allowed"] is True
        assert info["remaining"] == 6  # 10 - 3 - 1

    def test_is_allowed_at_limit(self, limiter, mock_redis):
        """Test that requests at limit are denied."""
        mock_pipe = MagicMock()
        mock_redis.pipeline.return_value = mock_pipe
        mock_pipe.execute.return_value = [None, 10]  # 10 requests = at limit
        mock_redis.zrange.return_value = [(b"123", time.time() - 30)]

        allowed, info = limiter.is_allowed(
            identifier="user:123",
            action="api",
            max_requests=10,
            window_seconds=60
        )

        assert allowed is False
        assert info["allowed"] is False
        assert info["remaining"] == 0
        assert "retry_after" in info

    def test_get_usage(self, limiter, mock_redis):
        """Test getting current usage."""
        mock_redis.zremrangebyscore.return_value = 0
        mock_redis.zcard.return_value = 5

        usage = limiter.get_usage("user:123", "api", window_seconds=60)

        assert usage == 5

    def test_reset(self, limiter, mock_redis):
        """Test resetting rate limit."""
        mock_redis.delete.return_value = 1

        result = limiter.reset("user:123", "api")

        assert result is True
        mock_redis.delete.assert_called_once()


class TestTokenBucketLimiter:
    """Test cases for TokenBucketLimiter class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('utils.rate_limiter.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def bucket(self, mock_redis):
        """Create TokenBucketLimiter instance."""
        from utils.rate_limiter import TokenBucketLimiter
        return TokenBucketLimiter(prefix="test_bucket")

    def test_consume_from_full_bucket(self, bucket, mock_redis):
        """Test consuming from a full bucket."""
        mock_redis.hgetall.return_value = {}  # Empty = new bucket
        mock_redis.hset.return_value = 1
        mock_redis.expire.return_value = True

        success, remaining = bucket.consume(
            identifier="user:123",
            tokens=1,
            bucket_size=10,
            refill_rate=1.0
        )

        assert success is True
        assert remaining == 9

    def test_consume_from_empty_bucket(self, bucket, mock_redis):
        """Test consuming from an empty bucket."""
        # Bucket with 0 tokens
        mock_redis.hgetall.return_value = {
            b'tokens': b'0',
            b'last_update': str(time.time()).encode()
        }

        success, remaining = bucket.consume(
            identifier="user:123",
            tokens=1,
            bucket_size=10,
            refill_rate=1.0
        )

        assert success is False
        assert remaining == 0


class TestFixedWindowLimiter:
    """Test cases for FixedWindowLimiter class."""

    @pytest.fixture
    def mock_redis(self):
        """Create a mock Redis connection."""
        with patch('utils.rate_limiter.get_redis_client') as mock:
            mock_client = MagicMock()
            mock_redis = MagicMock()
            mock_client.connection = mock_redis
            mock.return_value = mock_client
            yield mock_redis

    @pytest.fixture
    def fixed(self, mock_redis):
        """Create FixedWindowLimiter instance."""
        from utils.rate_limiter import FixedWindowLimiter
        return FixedWindowLimiter(prefix="test_fixed")

    def test_is_allowed_first_request(self, fixed, mock_redis):
        """Test first request in a window."""
        mock_redis.incr.return_value = 1
        mock_redis.expire.return_value = True

        allowed, count = fixed.is_allowed(
            identifier="user:123",
            max_requests=10,
            window_seconds=60
        )

        assert allowed is True
        assert count == 1

    def test_is_allowed_at_limit(self, fixed, mock_redis):
        """Test request at the limit."""
        mock_redis.incr.return_value = 11  # Over limit

        allowed, count = fixed.is_allowed(
            identifier="user:123",
            max_requests=10,
            window_seconds=60
        )

        assert allowed is False
        assert count == 11

