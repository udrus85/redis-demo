"""
List Operations Module

Provides operations for Redis list data type.
Lists in Redis are linked lists of string values.
"""

from typing import List, Optional, Union
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class ListOperations:
    """
    Operations for Redis lists.

    Redis lists are implemented as linked lists, making them ideal for:
    - Message queues
    - Activity feeds
    - Task lists
    - Recent items tracking
    """

    def __init__(self):
        """Initialize with Redis client connection."""
        self.client = get_redis_client()
        self.redis = self.client.connection

    def push_left(self, key: str, *values: str) -> int:
        """
        Push values to the left (head) of the list.

        Args:
            key: The list key.
            *values: Values to push.

        Returns:
            int: Length of list after push.

        Example:
            >>> ops = ListOperations()
            >>> ops.push_left("queue", "task1", "task2")
            2
        """
        try:
            return self.redis.lpush(key, *values)
        except redis.RedisError as e:
            print(f"Error pushing to list '{key}': {e}")
            return 0

    def push_right(self, key: str, *values: str) -> int:
        """
        Push values to the right (tail) of the list.

        Args:
            key: The list key.
            *values: Values to push.

        Returns:
            int: Length of list after push.
        """
        try:
            return self.redis.rpush(key, *values)
        except redis.RedisError as e:
            print(f"Error pushing to list '{key}': {e}")
            return 0

    def pop_left(self, key: str) -> Optional[str]:
        """
        Remove and return the first element.

        Args:
            key: The list key.

        Returns:
            The first element, or None if list is empty.
        """
        try:
            value = self.redis.lpop(key)
            return value.decode('utf-8') if value else None
        except redis.RedisError as e:
            print(f"Error popping from list '{key}': {e}")
            return None

    def pop_right(self, key: str) -> Optional[str]:
        """
        Remove and return the last element.

        Args:
            key: The list key.

        Returns:
            The last element, or None if list is empty.
        """
        try:
            value = self.redis.rpop(key)
            return value.decode('utf-8') if value else None
        except redis.RedisError as e:
            print(f"Error popping from list '{key}': {e}")
            return None

    def get_range(self, key: str, start: int = 0, end: int = -1) -> List[str]:
        """
        Get a range of elements from the list.

        Args:
            key: The list key.
            start: Start index (0-based, negative counts from end).
            end: End index (inclusive, -1 means last element).

        Returns:
            List of elements in the range.

        Example:
            >>> ops.get_range("mylist", 0, 2)  # First 3 elements
            ['a', 'b', 'c']
        """
        try:
            values = self.redis.lrange(key, start, end)
            return [v.decode('utf-8') for v in values]
        except redis.RedisError as e:
            print(f"Error getting range from list '{key}': {e}")
            return []

    def get_all(self, key: str) -> List[str]:
        """
        Get all elements from the list.

        Args:
            key: The list key.

        Returns:
            List of all elements.
        """
        return self.get_range(key, 0, -1)

    def get_by_index(self, key: str, index: int) -> Optional[str]:
        """
        Get element at specific index.

        Args:
            key: The list key.
            index: The index (negative counts from end).

        Returns:
            The element, or None if index is out of range.
        """
        try:
            value = self.redis.lindex(key, index)
            return value.decode('utf-8') if value else None
        except redis.RedisError as e:
            print(f"Error getting index from list '{key}': {e}")
            return None

    def set_by_index(self, key: str, index: int, value: str) -> bool:
        """
        Set element at specific index.

        Args:
            key: The list key.
            index: The index.
            value: The new value.

        Returns:
            bool: True if successful.
        """
        try:
            self.redis.lset(key, index, value)
            return True
        except redis.RedisError as e:
            print(f"Error setting index in list '{key}': {e}")
            return False

    def length(self, key: str) -> int:
        """
        Get the length of the list.

        Args:
            key: The list key.

        Returns:
            int: Number of elements.
        """
        try:
            return self.redis.llen(key)
        except redis.RedisError as e:
            print(f"Error getting list length '{key}': {e}")
            return 0

    def trim(self, key: str, start: int, end: int) -> bool:
        """
        Trim list to specified range.

        Useful for keeping only recent items (e.g., last 100).

        Args:
            key: The list key.
            start: Start index to keep.
            end: End index to keep (inclusive).

        Returns:
            bool: True if successful.

        Example:
            >>> ops.trim("activity", 0, 99)  # Keep last 100
        """
        try:
            self.redis.ltrim(key, start, end)
            return True
        except redis.RedisError as e:
            print(f"Error trimming list '{key}': {e}")
            return False

    def remove(self, key: str, value: str, count: int = 0) -> int:
        """
        Remove occurrences of value from list.

        Args:
            key: The list key.
            value: Value to remove.
            count: Number of occurrences to remove.
                   0 = all, positive = from head, negative = from tail.

        Returns:
            int: Number of removed elements.
        """
        try:
            return self.redis.lrem(key, count, value)
        except redis.RedisError as e:
            print(f"Error removing from list '{key}': {e}")
            return 0

    def blocking_pop_left(self, key: str, timeout: int = 0) -> Optional[tuple]:
        """
        Blocking pop from left (for queue consumers).

        Args:
            key: The list key.
            timeout: Seconds to wait (0 = forever).

        Returns:
            Tuple of (key, value) or None on timeout.
        """
        try:
            result = self.redis.blpop(key, timeout=timeout)
            if result:
                return (result[0].decode('utf-8'), result[1].decode('utf-8'))
            return None
        except redis.RedisError as e:
            print(f"Error in blocking pop '{key}': {e}")
            return None

    def move(self, source: str, destination: str, src_side: str = 'RIGHT',
             dest_side: str = 'LEFT') -> Optional[str]:
        """
        Atomically move element between lists.

        Args:
            source: Source list key.
            destination: Destination list key.
            src_side: 'LEFT' or 'RIGHT' (where to pop from).
            dest_side: 'LEFT' or 'RIGHT' (where to push to).

        Returns:
            The moved element, or None if source is empty.
        """
        try:
            value = self.redis.lmove(source, destination, src_side, dest_side)
            return value.decode('utf-8') if value else None
        except redis.RedisError as e:
            print(f"Error moving between lists: {e}")
            return None

