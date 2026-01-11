"""
Hash Operations Module

Provides operations for Redis hash data type.
Hashes are maps of field-value pairs, ideal for representing objects.
"""

from typing import Dict, List, Optional, Union
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class HashOperations:
    """
    Operations for Redis hashes.

    Hashes are perfect for storing objects like:
    - User profiles
    - Product details
    - Configuration settings
    - Session data
    """

    def __init__(self):
        """Initialize with Redis client connection."""
        self.client = get_redis_client()
        self.redis = self.client.connection

    def set_field(self, key: str, field: str, value: Union[str, int, float]) -> int:
        """
        Set a single field in a hash.

        Args:
            key: The hash key.
            field: The field name.
            value: The field value.

        Returns:
            int: 1 if field is new, 0 if updated.

        Example:
            >>> ops = HashOperations()
            >>> ops.set_field("user:1", "name", "Alice")
            1
        """
        try:
            return self.redis.hset(key, field, value)
        except redis.RedisError as e:
            print(f"Error setting hash field '{key}:{field}': {e}")
            return 0

    def set_many(self, key: str, mapping: Dict[str, Union[str, int, float]]) -> bool:
        """
        Set multiple fields at once.

        Args:
            key: The hash key.
            mapping: Dictionary of field-value pairs.

        Returns:
            bool: True if successful.

        Example:
            >>> ops.set_many("user:1", {"name": "Alice", "age": "30"})
            True
        """
        try:
            self.redis.hset(key, mapping=mapping)
            return True
        except redis.RedisError as e:
            print(f"Error setting hash fields '{key}': {e}")
            return False

    def get_field(self, key: str, field: str) -> Optional[str]:
        """
        Get a single field value.

        Args:
            key: The hash key.
            field: The field name.

        Returns:
            The field value, or None if not found.
        """
        try:
            value = self.redis.hget(key, field)
            return value.decode('utf-8') if value else None
        except redis.RedisError as e:
            print(f"Error getting hash field '{key}:{field}': {e}")
            return None

    def get_many(self, key: str, *fields: str) -> Dict[str, Optional[str]]:
        """
        Get multiple fields at once.

        Args:
            key: The hash key.
            *fields: Field names to retrieve.

        Returns:
            Dictionary of field-value pairs.
        """
        try:
            values = self.redis.hmget(key, *fields)
            return {
                field: (v.decode('utf-8') if v else None)
                for field, v in zip(fields, values)
            }
        except redis.RedisError as e:
            print(f"Error getting hash fields '{key}': {e}")
            return {}

    def get_all(self, key: str) -> Dict[str, str]:
        """
        Get all fields and values from a hash.

        Args:
            key: The hash key.

        Returns:
            Dictionary of all field-value pairs.

        Example:
            >>> ops.get_all("user:1")
            {'name': 'Alice', 'age': '30', 'email': 'alice@example.com'}
        """
        try:
            result = self.redis.hgetall(key)
            return {
                k.decode('utf-8'): v.decode('utf-8')
                for k, v in result.items()
            }
        except redis.RedisError as e:
            print(f"Error getting all hash fields '{key}': {e}")
            return {}

    def delete_fields(self, key: str, *fields: str) -> int:
        """
        Delete one or more fields from a hash.

        Args:
            key: The hash key.
            *fields: Fields to delete.

        Returns:
            int: Number of fields deleted.
        """
        try:
            return self.redis.hdel(key, *fields)
        except redis.RedisError as e:
            print(f"Error deleting hash fields '{key}': {e}")
            return 0

    def exists(self, key: str, field: str) -> bool:
        """
        Check if a field exists in the hash.

        Args:
            key: The hash key.
            field: The field name.

        Returns:
            bool: True if field exists.
        """
        try:
            return self.redis.hexists(key, field)
        except redis.RedisError as e:
            print(f"Error checking hash field '{key}:{field}': {e}")
            return False

    def get_keys(self, key: str) -> List[str]:
        """
        Get all field names in a hash.

        Args:
            key: The hash key.

        Returns:
            List of field names.
        """
        try:
            keys = self.redis.hkeys(key)
            return [k.decode('utf-8') for k in keys]
        except redis.RedisError as e:
            print(f"Error getting hash keys '{key}': {e}")
            return []

    def get_values(self, key: str) -> List[str]:
        """
        Get all values in a hash.

        Args:
            key: The hash key.

        Returns:
            List of values.
        """
        try:
            values = self.redis.hvals(key)
            return [v.decode('utf-8') for v in values]
        except redis.RedisError as e:
            print(f"Error getting hash values '{key}': {e}")
            return []

    def length(self, key: str) -> int:
        """
        Get the number of fields in a hash.

        Args:
            key: The hash key.

        Returns:
            int: Number of fields.
        """
        try:
            return self.redis.hlen(key)
        except redis.RedisError as e:
            print(f"Error getting hash length '{key}': {e}")
            return 0

    def increment(self, key: str, field: str, amount: int = 1) -> int:
        """
        Increment a numeric field.

        Args:
            key: The hash key.
            field: The field name.
            amount: Amount to increment by.

        Returns:
            int: New value after increment.
        """
        try:
            return self.redis.hincrby(key, field, amount)
        except redis.RedisError as e:
            print(f"Error incrementing hash field '{key}:{field}': {e}")
            return 0

    def increment_float(self, key: str, field: str, amount: float) -> float:
        """
        Increment a float field.

        Args:
            key: The hash key.
            field: The field name.
            amount: Amount to increment by.

        Returns:
            float: New value after increment.
        """
        try:
            return self.redis.hincrbyfloat(key, field, amount)
        except redis.RedisError as e:
            print(f"Error incrementing hash field '{key}:{field}': {e}")
            return 0.0

    def set_if_not_exists(self, key: str, field: str, value: str) -> bool:
        """
        Set field only if it doesn't exist.

        Args:
            key: The hash key.
            field: The field name.
            value: The value to set.

        Returns:
            bool: True if field was set, False if it existed.
        """
        try:
            return bool(self.redis.hsetnx(key, field, value))
        except redis.RedisError as e:
            print(f"Error in hsetnx '{key}:{field}': {e}")
            return False

