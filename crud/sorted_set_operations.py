"""
Sorted Set Operations Module

Provides operations for Redis sorted sets (ZSET).
Sorted sets are sets where each member has an associated score for ranking.
"""

from typing import List, Optional, Tuple, Union
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class SortedSetOperations:
    """
    Operations for Redis sorted sets.
    
    Sorted sets are perfect for:
    - Leaderboards and rankings
    - Priority queues
    - Time-series data
    - Rate limiting with scores
    - Autocomplete suggestions
    """
    
    def __init__(self):
        """Initialize with Redis client connection."""
        self.client = get_redis_client()
        self.redis = self.client.connection
    
    def add(
        self, 
        key: str, 
        *args: Union[Tuple[float, str], dict],
        nx: bool = False,
        xx: bool = False,
        gt: bool = False,
        lt: bool = False
    ) -> int:
        """
        Add members with scores to a sorted set.
        
        Args:
            key: The sorted set key.
            *args: Either (score, member) tuples or a dict {member: score}.
            nx: Only add new members (don't update existing).
            xx: Only update existing members (don't add new).
            gt: Only update if new score > current score.
            lt: Only update if new score < current score.
        
        Returns:
            int: Number of members added.
        
        Example:
            >>> ops = SortedSetOperations()
            >>> ops.add("leaderboard", (100, "alice"), (85, "bob"))
            2
            >>> ops.add("leaderboard", {"charlie": 95, "dave": 88})
            2
        """
        try:
            # Convert args to mapping
            if len(args) == 1 and isinstance(args[0], dict):
                mapping = args[0]
            else:
                mapping = {member: score for score, member in args}
            
            return self.redis.zadd(key, mapping, nx=nx, xx=xx, gt=gt, lt=lt)
        except redis.RedisError as e:
            print(f"Error adding to sorted set '{key}': {e}")
            return 0
    
    def get_score(self, key: str, member: str) -> Optional[float]:
        """
        Get the score of a member.
        
        Args:
            key: The sorted set key.
            member: The member name.
        
        Returns:
            The score, or None if member doesn't exist.
        """
        try:
            return self.redis.zscore(key, member)
        except redis.RedisError as e:
            print(f"Error getting score from '{key}': {e}")
            return None
    
    def get_rank(self, key: str, member: str, reverse: bool = False) -> Optional[int]:
        """
        Get the rank of a member (0-based).
        
        Args:
            key: The sorted set key.
            member: The member name.
            reverse: If True, rank from highest to lowest.
        
        Returns:
            The rank (0 = highest/lowest), or None if not found.
        
        Example:
            >>> ops.get_rank("leaderboard", "alice", reverse=True)
            0  # Alice is #1 (rank 0) when sorted high to low
        """
        try:
            if reverse:
                return self.redis.zrevrank(key, member)
            return self.redis.zrank(key, member)
        except redis.RedisError as e:
            print(f"Error getting rank from '{key}': {e}")
            return None
    
    def get_range(
        self, 
        key: str, 
        start: int = 0, 
        end: int = -1,
        reverse: bool = False,
        with_scores: bool = False
    ) -> List[Union[str, Tuple[str, float]]]:
        """
        Get members by rank range.
        
        Args:
            key: The sorted set key.
            start: Start rank (0-based).
            end: End rank (inclusive, -1 = last).
            reverse: If True, return highest scores first.
            with_scores: If True, return (member, score) tuples.
        
        Returns:
            List of members or (member, score) tuples.
        
        Example:
            >>> ops.get_range("leaderboard", 0, 2, reverse=True, with_scores=True)
            [('alice', 100.0), ('charlie', 95.0), ('dave', 88.0)]
        """
        try:
            if reverse:
                result = self.redis.zrevrange(key, start, end, withscores=with_scores)
            else:
                result = self.redis.zrange(key, start, end, withscores=with_scores)
            
            if with_scores:
                return [(m.decode('utf-8'), s) for m, s in result]
            return [m.decode('utf-8') for m in result]
        except redis.RedisError as e:
            print(f"Error getting range from '{key}': {e}")
            return []
    
    def get_range_by_score(
        self,
        key: str,
        min_score: float = float('-inf'),
        max_score: float = float('inf'),
        offset: int = 0,
        count: int = None,
        with_scores: bool = False
    ) -> List[Union[str, Tuple[str, float]]]:
        """
        Get members by score range.
        
        Args:
            key: The sorted set key.
            min_score: Minimum score (inclusive).
            max_score: Maximum score (inclusive).
            offset: Number of members to skip.
            count: Maximum members to return.
            with_scores: Include scores in result.
        
        Returns:
            List of members in the score range.
        """
        try:
            result = self.redis.zrangebyscore(
                key, min_score, max_score,
                start=offset if count else None,
                num=count,
                withscores=with_scores
            )
            
            if with_scores:
                return [(m.decode('utf-8'), s) for m, s in result]
            return [m.decode('utf-8') for m in result]
        except redis.RedisError as e:
            print(f"Error getting range by score from '{key}': {e}")
            return []
    
    def increment(self, key: str, member: str, amount: float = 1.0) -> float:
        """
        Increment a member's score.
        
        Args:
            key: The sorted set key.
            member: The member name.
            amount: Amount to add to score.
        
        Returns:
            float: New score after increment.
        
        Example:
            >>> ops.add("scores", (0, "player1"))
            >>> ops.increment("scores", "player1", 10)
            10.0
        """
        try:
            return self.redis.zincrby(key, amount, member)
        except redis.RedisError as e:
            print(f"Error incrementing score in '{key}': {e}")
            return 0.0
    
    def remove(self, key: str, *members: str) -> int:
        """
        Remove members from the sorted set.
        
        Args:
            key: The sorted set key.
            *members: Members to remove.
        
        Returns:
            int: Number of members removed.
        """
        try:
            return self.redis.zrem(key, *members)
        except redis.RedisError as e:
            print(f"Error removing from sorted set '{key}': {e}")
            return 0
    
    def remove_by_rank(self, key: str, start: int, end: int) -> int:
        """
        Remove members by rank range.
        
        Args:
            key: The sorted set key.
            start: Start rank.
            end: End rank (inclusive).
        
        Returns:
            int: Number of members removed.
        """
        try:
            return self.redis.zremrangebyrank(key, start, end)
        except redis.RedisError as e:
            print(f"Error removing by rank from '{key}': {e}")
            return 0
    
    def remove_by_score(self, key: str, min_score: float, max_score: float) -> int:
        """
        Remove members by score range.
        
        Args:
            key: The sorted set key.
            min_score: Minimum score.
            max_score: Maximum score.
        
        Returns:
            int: Number of members removed.
        """
        try:
            return self.redis.zremrangebyscore(key, min_score, max_score)
        except redis.RedisError as e:
            print(f"Error removing by score from '{key}': {e}")
            return 0
    
    def size(self, key: str) -> int:
        """
        Get the number of members in the sorted set.
        
        Args:
            key: The sorted set key.
        
        Returns:
            int: Number of members.
        """
        try:
            return self.redis.zcard(key)
        except redis.RedisError as e:
            print(f"Error getting size of '{key}': {e}")
            return 0
    
    def count_by_score(self, key: str, min_score: float, max_score: float) -> int:
        """
        Count members in a score range.
        
        Args:
            key: The sorted set key.
            min_score: Minimum score.
            max_score: Maximum score.
        
        Returns:
            int: Number of members in range.
        """
        try:
            return self.redis.zcount(key, min_score, max_score)
        except redis.RedisError as e:
            print(f"Error counting in '{key}': {e}")
            return 0
    
    def pop_min(self, key: str, count: int = 1) -> List[Tuple[str, float]]:
        """
        Remove and return members with lowest scores.
        
        Args:
            key: The sorted set key.
            count: Number of members to pop.
        
        Returns:
            List of (member, score) tuples.
        """
        try:
            result = self.redis.zpopmin(key, count)
            return [(m.decode('utf-8'), s) for m, s in result]
        except redis.RedisError as e:
            print(f"Error popping min from '{key}': {e}")
            return []
    
    def pop_max(self, key: str, count: int = 1) -> List[Tuple[str, float]]:
        """
        Remove and return members with highest scores.
        
        Args:
            key: The sorted set key.
            count: Number of members to pop.
        
        Returns:
            List of (member, score) tuples.
        """
        try:
            result = self.redis.zpopmax(key, count)
            return [(m.decode('utf-8'), s) for m, s in result]
        except redis.RedisError as e:
            print(f"Error popping max from '{key}': {e}")
            return []


class Leaderboard:
    """
    High-level leaderboard implementation using sorted sets.
    
    Provides a simple API for gaming leaderboards, rankings, etc.
    """
    
    def __init__(self, name: str, max_entries: int = None):
        """
        Initialize a leaderboard.
        
        Args:
            name: Unique name for this leaderboard.
            max_entries: Maximum entries to keep (None = unlimited).
        """
        self.name = name
        self.key = f"leaderboard:{name}"
        self.max_entries = max_entries
        self.ops = SortedSetOperations()
    
    def add_score(self, player: str, score: float) -> int:
        """
        Add or update a player's score.
        
        Args:
            player: Player identifier.
            score: The score to set.
        
        Returns:
            int: Player's new rank (1-based).
        """
        self.ops.add(self.key, (score, player))
        
        # Trim if max_entries is set
        if self.max_entries:
            size = self.ops.size(self.key)
            if size > self.max_entries:
                self.ops.remove_by_rank(self.key, 0, size - self.max_entries - 1)
        
        rank = self.ops.get_rank(self.key, player, reverse=True)
        return rank + 1 if rank is not None else 0
    
    def increment_score(self, player: str, amount: float) -> Tuple[float, int]:
        """
        Increment a player's score.
        
        Args:
            player: Player identifier.
            amount: Points to add.
        
        Returns:
            Tuple of (new_score, new_rank).
        """
        new_score = self.ops.increment(self.key, player, amount)
        rank = self.ops.get_rank(self.key, player, reverse=True)
        return new_score, rank + 1 if rank is not None else 0
    
    def get_rank(self, player: str) -> Optional[int]:
        """
        Get a player's rank (1-based).
        
        Returns:
            Rank (1 = first place), or None if not on leaderboard.
        """
        rank = self.ops.get_rank(self.key, player, reverse=True)
        return rank + 1 if rank is not None else None
    
    def get_score(self, player: str) -> Optional[float]:
        """Get a player's score."""
        return self.ops.get_score(self.key, player)
    
    def get_top(self, count: int = 10) -> List[dict]:
        """
        Get top players.
        
        Args:
            count: Number of top players to return.
        
        Returns:
            List of dicts with rank, player, score.
        """
        results = self.ops.get_range(
            self.key, 0, count - 1, 
            reverse=True, 
            with_scores=True
        )
        
        return [
            {"rank": i + 1, "player": player, "score": score}
            for i, (player, score) in enumerate(results)
        ]
    
    def get_around(self, player: str, count: int = 5) -> List[dict]:
        """
        Get players around a specific player's rank.
        
        Args:
            player: The player to center around.
            count: Number of players above and below.
        
        Returns:
            List of dicts with rank, player, score.
        """
        rank = self.ops.get_rank(self.key, player, reverse=True)
        if rank is None:
            return []
        
        start = max(0, rank - count)
        end = rank + count
        
        results = self.ops.get_range(
            self.key, start, end,
            reverse=True,
            with_scores=True
        )
        
        return [
            {"rank": start + i + 1, "player": p, "score": s}
            for i, (p, s) in enumerate(results)
        ]
    
    def remove_player(self, player: str) -> bool:
        """Remove a player from the leaderboard."""
        return self.ops.remove(self.key, player) > 0
    
    def size(self) -> int:
        """Get the number of players on the leaderboard."""
        return self.ops.size(self.key)
    
    def clear(self) -> bool:
        """Clear the entire leaderboard."""
        try:
            self.ops.redis.delete(self.key)
            return True
        except redis.RedisError:
            return False

