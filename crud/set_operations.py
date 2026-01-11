"""
Set Operations Module

Provides operations for Redis set data type.
Sets are unordered collections of unique strings.
"""

from typing import List, Optional, Set
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class SetOperations:
    """
    Operations for Redis sets.

    Sets are useful for:
    - Tracking unique items (unique visitors, tags)
    - Relationships (followers, friends)
    - Set operations (union, intersection, difference)
    """

    def __init__(self):
        """Initialize with Redis client connection."""
        self.client = get_redis_client()
        self.redis = self.client.connection

    def add(self, key: str, *values: str) -> int:
        """
        Add one or more members to a set.

        Args:
            key: The set key.
            *values: Values to add.

        Returns:
            int: Number of new members added (excludes existing).

        Example:
            >>> ops = SetOperations()
            >>> ops.add("tags:post:1", "python", "redis", "tutorial")
            3
        """
        try:
            return self.redis.sadd(key, *values)
        except redis.RedisError as e:
            print(f"Error adding to set '{key}': {e}")
            return 0

    def remove(self, key: str, *values: str) -> int:
        """
        Remove one or more members from a set.

        Args:
            key: The set key.
            *values: Values to remove.

        Returns:
            int: Number of members removed.
        """
        try:
            return self.redis.srem(key, *values)
        except redis.RedisError as e:
            print(f"Error removing from set '{key}': {e}")
            return 0

    def pop(self, key: str, count: int = 1) -> List[str]:
        """
        Remove and return random members.

        Args:
            key: The set key.
            count: Number of members to pop.

        Returns:
            List of removed members.
        """
        try:
            result = self.redis.spop(key, count)
            if isinstance(result, bytes):
                return [result.decode('utf-8')]
            return [v.decode('utf-8') for v in result] if result else []
        except redis.RedisError as e:
            print(f"Error popping from set '{key}': {e}")
            return []

    def get_random(self, key: str, count: int = 1) -> List[str]:
        """
        Get random members without removing them.

        Args:
            key: The set key.
            count: Number of members to get.

        Returns:
            List of random members.
        """
        try:
            result = self.redis.srandmember(key, count)
            if isinstance(result, bytes):
                return [result.decode('utf-8')]
            return [v.decode('utf-8') for v in result] if result else []
        except redis.RedisError as e:
            print(f"Error getting random from set '{key}': {e}")
            return []

    def members(self, key: str) -> Set[str]:
        """
        Get all members of a set.

        Args:
            key: The set key.

        Returns:
            Set of all members.
        """
        try:
            result = self.redis.smembers(key)
            return {v.decode('utf-8') for v in result}
        except redis.RedisError as e:
            print(f"Error getting set members '{key}': {e}")
            return set()

    def is_member(self, key: str, value: str) -> bool:
        """
        Check if value is a member of the set.

        Args:
            key: The set key.
            value: Value to check.

        Returns:
            bool: True if value is in the set.
        """
        try:
            return self.redis.sismember(key, value)
        except redis.RedisError as e:
            print(f"Error checking set membership '{key}': {e}")
            return False

    def size(self, key: str) -> int:
        """
        Get the number of members in a set.

        Args:
            key: The set key.

        Returns:
            int: Number of members (cardinality).
        """
        try:
            return self.redis.scard(key)
        except redis.RedisError as e:
            print(f"Error getting set size '{key}': {e}")
            return 0

    def union(self, *keys: str) -> Set[str]:
        """
        Get union of multiple sets.

        Args:
            *keys: Set keys to union.

        Returns:
            Set containing all unique members from all sets.

        Example:
            >>> ops.union("set1", "set2", "set3")
            {'a', 'b', 'c', 'd', 'e'}
        """
        try:
            result = self.redis.sunion(*keys)
            return {v.decode('utf-8') for v in result}
        except redis.RedisError as e:
            print(f"Error computing set union: {e}")
            return set()

    def intersection(self, *keys: str) -> Set[str]:
        """
        Get intersection of multiple sets.

        Args:
            *keys: Set keys to intersect.

        Returns:
            Set containing members present in all sets.

        Example:
            >>> # Find common followers
            >>> ops.intersection("followers:user1", "followers:user2")
            {'alice', 'bob'}
        """
        try:
            result = self.redis.sinter(*keys)
            return {v.decode('utf-8') for v in result}
        except redis.RedisError as e:
            print(f"Error computing set intersection: {e}")
            return set()

    def difference(self, key: str, *other_keys: str) -> Set[str]:
        """
        Get difference between sets.

        Args:
            key: The base set.
            *other_keys: Sets to subtract.

        Returns:
            Set of members in first set but not in others.

        Example:
            >>> # Find unique followers
            >>> ops.difference("followers:user1", "followers:user2")
            {'charlie', 'dave'}
        """
        try:
            result = self.redis.sdiff(key, *other_keys)
            return {v.decode('utf-8') for v in result}
        except redis.RedisError as e:
            print(f"Error computing set difference: {e}")
            return set()

    def union_store(self, destination: str, *keys: str) -> int:
        """
        Store union of sets in a new set.

        Args:
            destination: Key for the resulting set.
            *keys: Sets to union.

        Returns:
            int: Size of the resulting set.
        """
        try:
            return self.redis.sunionstore(destination, *keys)
        except redis.RedisError as e:
            print(f"Error storing set union: {e}")
            return 0

    def intersection_store(self, destination: str, *keys: str) -> int:
        """
        Store intersection of sets in a new set.

        Args:
            destination: Key for the resulting set.
            *keys: Sets to intersect.

        Returns:
            int: Size of the resulting set.
        """
        try:
            return self.redis.sinterstore(destination, *keys)
        except redis.RedisError as e:
            print(f"Error storing set intersection: {e}")
            return 0

    def move(self, source: str, destination: str, value: str) -> bool:
        """
        Move a member from one set to another.

        Args:
            source: Source set key.
            destination: Destination set key.
            value: The member to move.

        Returns:
            bool: True if member was moved.
        """
        try:
            return self.redis.smove(source, destination, value)
        except redis.RedisError as e:
            print(f"Error moving set member: {e}")
            return False

