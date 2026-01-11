"""
Cache Manager Module

Provides caching utilities including a decorator for automatic function caching.
"""

import json
import functools
import hashlib
from typing import Any, Callable, Optional, Union
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class CacheManager:
    """
    Redis-based cache manager with various caching strategies.
    """

    DEFAULT_TTL = 3600  # 1 hour

    def __init__(self, prefix: str = "cache"):
        """
        Initialize cache manager.

        Args:
            prefix: Prefix for all cache keys.
        """
        self.client = get_redis_client()
        self.redis = self.client.connection
        self.prefix = prefix

    def _make_key(self, key: str) -> str:
        """Generate full cache key with prefix."""
        return f"{self.prefix}:{key}"

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            key: Cache key.

        Returns:
            Cached value or None if not found.
        """
        try:
            full_key = self._make_key(key)
            value = self.redis.get(full_key)
            if value:
                return json.loads(value.decode('utf-8'))
            return None
        except (redis.RedisError, json.JSONDecodeError) as e:
            print(f"Cache get error: {e}")
            return None

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key.
            value: Value to cache (must be JSON serializable).
            ttl: Time-to-live in seconds.

        Returns:
            bool: True if successful.
        """
        try:
            full_key = self._make_key(key)
            json_value = json.dumps(value)
            if ttl is None:
                ttl = self.DEFAULT_TTL
            return bool(self.redis.setex(full_key, ttl, json_value))
        except (redis.RedisError, TypeError) as e:
            print(f"Cache set error: {e}")
            return False

    def delete(self, key: str) -> bool:
        """
        Delete value from cache.

        Args:
            key: Cache key.

        Returns:
            bool: True if key was deleted.
        """
        try:
            full_key = self._make_key(key)
            return self.redis.delete(full_key) > 0
        except redis.RedisError as e:
            print(f"Cache delete error: {e}")
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            full_key = self._make_key(key)
            return self.redis.exists(full_key) > 0
        except redis.RedisError:
            return False

    def clear_prefix(self, pattern: str = "*") -> int:
        """
        Clear all keys matching pattern under this cache prefix.

        Args:
            pattern: Pattern to match (default: all).

        Returns:
            int: Number of keys deleted.
        """
        try:
            full_pattern = f"{self.prefix}:{pattern}"
            keys = list(self.redis.scan_iter(match=full_pattern))
            if keys:
                return self.redis.delete(*keys)
            return 0
        except redis.RedisError as e:
            print(f"Cache clear error: {e}")
            return 0

    def get_or_set(
        self,
        key: str,
        default_func: Callable[[], Any],
        ttl: Optional[int] = None
    ) -> Any:
        """
        Get value from cache, or compute and cache it.

        Args:
            key: Cache key.
            default_func: Function to compute value if not cached.
            ttl: Time-to-live in seconds.

        Returns:
            Cached or computed value.
        """
        value = self.get(key)
        if value is not None:
            return value

        value = default_func()
        self.set(key, value, ttl)
        return value

    def increment(self, key: str, amount: int = 1) -> int:
        """
        Increment a cached counter.

        Args:
            key: Cache key.
            amount: Amount to increment.

        Returns:
            New value.
        """
        try:
            full_key = self._make_key(key)
            return self.redis.incrby(full_key, amount)
        except redis.RedisError as e:
            print(f"Cache increment error: {e}")
            return 0


def _generate_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """
    Generate a unique cache key based on function name and arguments.
    """
    # Create a string representation of the call
    key_parts = [func.__module__, func.__name__]

    # Add positional arguments
    for arg in args:
        key_parts.append(repr(arg))

    # Add keyword arguments (sorted for consistency)
    for k, v in sorted(kwargs.items()):
        key_parts.append(f"{k}={repr(v)}")

    # Create hash for long keys
    key_string = ":".join(key_parts)
    if len(key_string) > 200:
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        return f"{func.__name__}:{key_hash}"

    return key_string


def cached(
    ttl: int = 3600,
    prefix: str = "func_cache",
    key_builder: Optional[Callable[..., str]] = None
):
    """
    Decorator to cache function results in Redis.

    Args:
        ttl: Time-to-live in seconds (default: 1 hour).
        prefix: Cache key prefix.
        key_builder: Custom function to build cache key.

    Returns:
        Decorated function.

    Example:
        @cached(ttl=300)
        def expensive_calculation(x, y):
            # ... slow computation ...
            return result

        # First call: computes and caches
        result = expensive_calculation(1, 2)

        # Second call: returns from cache
        result = expensive_calculation(1, 2)
    """
    def decorator(func: Callable) -> Callable:
        cache = CacheManager(prefix=prefix)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                cache_key = _generate_cache_key(func, args, kwargs)

            # Try to get from cache
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result

            # Compute result
            result = func(*args, **kwargs)

            # Cache the result
            cache.set(cache_key, result, ttl)

            return result

        # Add cache control methods to the wrapper
        wrapper.cache_clear = lambda: cache.clear_prefix()
        wrapper.cache_delete = lambda *a, **kw: cache.delete(
            key_builder(*a, **kw) if key_builder else _generate_cache_key(func, a, kw)
        )

        return wrapper
    return decorator


def cached_property(ttl: int = 3600, prefix: str = "prop_cache"):
    """
    Decorator for caching property results.

    Unlike functools.cached_property, this uses Redis so the cache
    persists across instances and application restarts.

    Example:
        class User:
            def __init__(self, user_id):
                self.user_id = user_id

            @cached_property(ttl=300)
            def profile(self):
                # Expensive database lookup
                return fetch_profile(self.user_id)
    """
    def decorator(func: Callable) -> property:
        cache = CacheManager(prefix=prefix)

        @functools.wraps(func)
        def wrapper(self):
            # Use class name and instance identifier if available
            instance_id = getattr(self, 'id', None) or id(self)
            cache_key = f"{self.__class__.__name__}:{instance_id}:{func.__name__}"

            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result

            result = func(self)
            cache.set(cache_key, result, ttl)
            return result

        return property(wrapper)
    return decorator

