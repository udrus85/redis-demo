"""
String Operations Module

Provides CRUD operations for Redis string data type.
"""

from typing import Optional, Union
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class StringOperations:
    """
    CRUD operations for Redis strings.

    Strings are the most basic Redis data type, representing
    a sequence of bytes. They can store text, serialized objects,
    or binary data up to 512MB.
    """

    def __init__(self):
        """Initialize with Redis client connection."""
        self.client = get_redis_client()
        self.redis = self.client.connection

    def set(
        self,
        key: str,
        value: Union[str, int, float],
        ttl: Optional[int] = None,
        nx: bool = False,
        xx: bool = False
    ) -> bool:
        """
        Set a string value for the given key.

        Args:
            key: The key name.
            value: The value to store.
            ttl: Time-to-live in seconds (optional).
            nx: Only set if key does not exist.
            xx: Only set if key already exists.

        Returns:
            bool: True if the operation was successful.

        Example:
            >>> ops = StringOperations()
            >>> ops.set("user:1:name", "John Doe")
            True
            >>> ops.set("session:abc", "data", ttl=3600)  # Expires in 1 hour
            True
        """
        try:
            result = self.redis.set(
                key,
                value,
                ex=ttl,
                nx=nx,
                xx=xx
            )
            return result is not None and result is not False
        except redis.RedisError as e:
            print(f"Error setting key '{key}': {e}")
            return False

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get the value of a key.

        Args:
            key: The key name.
            default: Default value if key doesn't exist.

        Returns:
            The value as string, or default if not found.

        Example:
            >>> ops = StringOperations()
            >>> ops.get("user:1:name")
            'John Doe'
            >>> ops.get("nonexistent", default="N/A")
            'N/A'
        """
        try:
            value = self.redis.get(key)
            if value is None:
                return default
            return value.decode('utf-8') if isinstance(value, bytes) else value
        except redis.RedisError as e:
            print(f"Error getting key '{key}': {e}")
            return default

    def update(
        self,
        key: str,
        value: Union[str, int, float],
        ttl: Optional[int] = None
    ) -> bool:
        """
        Update an existing key's value.

        Only updates if the key exists (uses XX flag).

        Args:
            key: The key name.
            value: The new value.
            ttl: New TTL in seconds (optional).

        Returns:
            bool: True if updated, False if key doesn't exist.

        Example:
            >>> ops = StringOperations()
            >>> ops.set("counter", "10")
            >>> ops.update("counter", "20")
            True
        """
        return self.set(key, value, ttl=ttl, xx=True)

    def delete(self, *keys: str) -> int:
        """
        Delete one or more keys.

        Args:
            *keys: Variable number of key names to delete.

        Returns:
            int: Number of keys that were deleted.

        Example:
            >>> ops = StringOperations()
            >>> ops.delete("key1", "key2", "key3")
            3
        """
        try:
            if not keys:
                return 0
            return self.redis.delete(*keys)
        except redis.RedisError as e:
            print(f"Error deleting keys: {e}")
            return 0

    def exists(self, key: str) -> bool:
        """
        Check if a key exists.

        Args:
            key: The key name.

        Returns:
            bool: True if key exists.
        """
        try:
            return self.redis.exists(key) > 0
        except redis.RedisError as e:
            print(f"Error checking key '{key}': {e}")
            return False

    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment a numeric string value.

        Args:
            key: The key name.
            amount: Amount to increment by (default: 1).

        Returns:
            int: New value after increment, or None on error.

        Example:
            >>> ops = StringOperations()
            >>> ops.set("views", "100")
            >>> ops.increment("views")
            101
            >>> ops.increment("views", 10)
            111
        """
        try:
            if amount == 1:
                return self.redis.incr(key)
            return self.redis.incrby(key, amount)
        except redis.RedisError as e:
            print(f"Error incrementing key '{key}': {e}")
            return None

    def decrement(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Decrement a numeric string value.

        Args:
            key: The key name.
            amount: Amount to decrement by (default: 1).

        Returns:
            int: New value after decrement, or None on error.
        """
        try:
            if amount == 1:
                return self.redis.decr(key)
            return self.redis.decrby(key, amount)
        except redis.RedisError as e:
            print(f"Error decrementing key '{key}': {e}")
            return None

    def get_ttl(self, key: str) -> int:
        """
        Get the remaining TTL of a key.

        Args:
            key: The key name.

        Returns:
            int: TTL in seconds, -1 if no TTL, -2 if key doesn't exist.
        """
        try:
            return self.redis.ttl(key)
        except redis.RedisError as e:
            print(f"Error getting TTL for key '{key}': {e}")
            return -2

    def set_ttl(self, key: str, ttl: int) -> bool:
        """
        Set or update the TTL of an existing key.

        Args:
            key: The key name.
            ttl: Time-to-live in seconds.

        Returns:
            bool: True if TTL was set successfully.
        """
        try:
            return self.redis.expire(key, ttl)
        except redis.RedisError as e:
            print(f"Error setting TTL for key '{key}': {e}")
            return False

    def append(self, key: str, value: str) -> int:
        """
        Append a value to an existing string.

        Args:
            key: The key name.
            value: The value to append.

        Returns:
            int: Length of the string after append.
        """
        try:
            return self.redis.append(key, value)
        except redis.RedisError as e:
            print(f"Error appending to key '{key}': {e}")
            return 0

    def get_set(self, key: str, value: str) -> Optional[str]:
        """
        Set a new value and return the old value.

        Args:
            key: The key name.
            value: The new value.

        Returns:
            The old value, or None if key didn't exist.
        """
        try:
            old_value = self.redis.getset(key, value)
            if old_value is None:
                return None
            return old_value.decode('utf-8') if isinstance(old_value, bytes) else old_value
        except redis.RedisError as e:
            print(f"Error in getset for key '{key}': {e}")
            return None


# Convenience functions for quick access
_ops = None

def _get_ops() -> StringOperations:
    global _ops
    if _ops is None:
        _ops = StringOperations()
    return _ops

def set_value(key: str, value: Union[str, int, float], ttl: Optional[int] = None) -> bool:
    """Quick function to set a value."""
    return _get_ops().set(key, value, ttl=ttl)

def get_value(key: str, default: Optional[str] = None) -> Optional[str]:
    """Quick function to get a value."""
    return _get_ops().get(key, default)

def delete_value(*keys: str) -> int:
    """Quick function to delete values."""
    return _get_ops().delete(*keys)

def update_value(key: str, value: Union[str, int, float]) -> bool:
    """Quick function to update a value."""
    return _get_ops().update(key, value)

