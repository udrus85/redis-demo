"""
Rate Limiter Module

Provides rate limiting functionality using Redis.
Implements sliding window algorithm for accurate rate limiting.
"""

import time
from typing import Optional, Tuple
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class RateLimiter:
    """
    Redis-based rate limiter using sliding window algorithm.

    This is useful for:
    - API rate limiting
    - Login attempt limiting
    - Request throttling
    - Abuse prevention
    """

    def __init__(self, prefix: str = "ratelimit"):
        """
        Initialize rate limiter.

        Args:
            prefix: Prefix for all rate limit keys.
        """
        self.client = get_redis_client()
        self.redis = self.client.connection
        self.prefix = prefix

    def _make_key(self, identifier: str, action: str) -> str:
        """Generate the rate limit key."""
        return f"{self.prefix}:{action}:{identifier}"

    def is_allowed(
        self,
        identifier: str,
        action: str = "default",
        max_requests: int = 100,
        window_seconds: int = 60
    ) -> Tuple[bool, dict]:
        """
        Check if an action is allowed under rate limits.

        Uses sliding window log algorithm for accurate limiting.

        Args:
            identifier: Unique identifier (e.g., user_id, IP address).
            action: The action being rate limited (e.g., "api", "login").
            max_requests: Maximum requests allowed in the window.
            window_seconds: Time window in seconds.

        Returns:
            Tuple of (is_allowed, info_dict).
            info_dict contains: remaining, reset_at, retry_after

        Example:
            >>> limiter = RateLimiter()
            >>> allowed, info = limiter.is_allowed("user:123", "api", 100, 60)
            >>> if allowed:
            ...     process_request()
            ... else:
            ...     return "Rate limit exceeded", 429
        """
        key = self._make_key(identifier, action)
        now = time.time()
        window_start = now - window_seconds

        pipe = self.redis.pipeline()

        try:
            # Remove old entries outside the window
            pipe.zremrangebyscore(key, 0, window_start)

            # Count current requests in window
            pipe.zcard(key)

            # Execute pipeline
            results = pipe.execute()
            current_count = results[1]

            # Check if under limit
            if current_count < max_requests:
                # Add this request
                self.redis.zadd(key, {str(now): now})
                # Set expiry on the key
                self.redis.expire(key, window_seconds)

                remaining = max_requests - current_count - 1
                reset_at = now + window_seconds

                return True, {
                    "allowed": True,
                    "remaining": remaining,
                    "limit": max_requests,
                    "reset_at": reset_at,
                    "retry_after": 0
                }
            else:
                # Rate limited
                # Get oldest entry to calculate retry time
                oldest = self.redis.zrange(key, 0, 0, withscores=True)
                if oldest:
                    oldest_time = oldest[0][1]
                    retry_after = oldest_time + window_seconds - now
                else:
                    retry_after = window_seconds

                return False, {
                    "allowed": False,
                    "remaining": 0,
                    "limit": max_requests,
                    "reset_at": now + retry_after,
                    "retry_after": max(0, retry_after)
                }

        except redis.RedisError as e:
            print(f"Rate limiter error: {e}")
            # Fail open - allow request on error
            return True, {"allowed": True, "error": str(e)}

    def get_usage(
        self,
        identifier: str,
        action: str = "default",
        window_seconds: int = 60
    ) -> int:
        """
        Get current usage count for an identifier.

        Args:
            identifier: The unique identifier.
            action: The action being checked.
            window_seconds: Time window in seconds.

        Returns:
            int: Number of requests in the current window.
        """
        key = self._make_key(identifier, action)
        now = time.time()
        window_start = now - window_seconds

        try:
            # Clean old entries and count
            self.redis.zremrangebyscore(key, 0, window_start)
            return self.redis.zcard(key)
        except redis.RedisError as e:
            print(f"Rate limiter error: {e}")
            return 0

    def reset(self, identifier: str, action: str = "default") -> bool:
        """
        Reset rate limit for an identifier.

        Args:
            identifier: The unique identifier.
            action: The action to reset.

        Returns:
            bool: True if reset was successful.
        """
        key = self._make_key(identifier, action)
        try:
            self.redis.delete(key)
            return True
        except redis.RedisError as e:
            print(f"Rate limiter reset error: {e}")
            return False


class TokenBucketLimiter:
    """
    Token bucket rate limiter.

    Allows bursts up to bucket size, then limits to refill rate.
    Good for APIs that want to allow occasional bursts.
    """

    def __init__(self, prefix: str = "tokenbucket"):
        """Initialize token bucket limiter."""
        self.client = get_redis_client()
        self.redis = self.client.connection
        self.prefix = prefix

    def _make_key(self, identifier: str) -> str:
        """Generate the bucket key."""
        return f"{self.prefix}:{identifier}"

    def consume(
        self,
        identifier: str,
        tokens: int = 1,
        bucket_size: int = 10,
        refill_rate: float = 1.0
    ) -> Tuple[bool, int]:
        """
        Try to consume tokens from the bucket.

        Args:
            identifier: Unique identifier.
            tokens: Number of tokens to consume.
            bucket_size: Maximum bucket capacity.
            refill_rate: Tokens added per second.

        Returns:
            Tuple of (success, remaining_tokens).
        """
        key = self._make_key(identifier)
        now = time.time()

        try:
            # Get current bucket state
            data = self.redis.hgetall(key)

            if data:
                last_update = float(data.get(b'last_update', now))
                current_tokens = float(data.get(b'tokens', bucket_size))

                # Calculate tokens to add based on time passed
                time_passed = now - last_update
                tokens_to_add = time_passed * refill_rate
                current_tokens = min(bucket_size, current_tokens + tokens_to_add)
            else:
                current_tokens = bucket_size

            # Try to consume tokens
            if current_tokens >= tokens:
                new_tokens = current_tokens - tokens
                self.redis.hset(key, mapping={
                    'tokens': new_tokens,
                    'last_update': now
                })
                self.redis.expire(key, 3600)  # Cleanup after 1 hour of inactivity
                return True, int(new_tokens)
            else:
                # Update timestamp even on failure
                self.redis.hset(key, mapping={
                    'tokens': current_tokens,
                    'last_update': now
                })
                return False, int(current_tokens)

        except redis.RedisError as e:
            print(f"Token bucket error: {e}")
            return True, bucket_size  # Fail open


class FixedWindowLimiter:
    """
    Simple fixed window rate limiter.

    Less accurate than sliding window but simpler and faster.
    Good for less critical rate limiting needs.
    """

    def __init__(self, prefix: str = "fixedwindow"):
        """Initialize fixed window limiter."""
        self.client = get_redis_client()
        self.redis = self.client.connection
        self.prefix = prefix

    def is_allowed(
        self,
        identifier: str,
        max_requests: int = 100,
        window_seconds: int = 60
    ) -> Tuple[bool, int]:
        """
        Check if request is allowed in current window.

        Args:
            identifier: Unique identifier.
            max_requests: Maximum requests per window.
            window_seconds: Window size in seconds.

        Returns:
            Tuple of (is_allowed, current_count).
        """
        # Create key based on current time window
        window = int(time.time() / window_seconds)
        key = f"{self.prefix}:{identifier}:{window}"

        try:
            count = self.redis.incr(key)

            # Set expiry only on first request
            if count == 1:
                self.redis.expire(key, window_seconds)

            if count <= max_requests:
                return True, count
            else:
                return False, count

        except redis.RedisError as e:
            print(f"Fixed window error: {e}")
            return True, 0  # Fail open

