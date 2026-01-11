"""
Redis Client Module

Provides a singleton Redis connection manager for the application.
"""

import os
from typing import Optional

import redis
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class RedisClient:
    """
    Redis client wrapper with connection pooling support.

    This class implements a singleton pattern to ensure only one
    connection pool is created throughout the application lifecycle.
    """

    _instance: Optional['RedisClient'] = None
    _connection: Optional[redis.Redis] = None

    def __new__(cls) -> 'RedisClient':
        """Create a new instance only if one doesn't exist."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize Redis connection with environment configuration."""
        if self._connection is None:
            self._connection = self._create_connection()

    def _create_connection(self) -> redis.Redis:
        """
        Create a new Redis connection using environment variables.

        Returns:
            redis.Redis: Configured Redis connection instance.
        """
        host = os.getenv('REDIS_HOST', 'localhost')
        port = int(os.getenv('REDIS_PORT', 6379))
        db = int(os.getenv('REDIS_DB', 0))
        password = os.getenv('REDIS_PASSWORD') or None

        connection_pool = redis.ConnectionPool(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=False,
            max_connections=10
        )

        return redis.Redis(connection_pool=connection_pool)

    @property
    def connection(self) -> redis.Redis:
        """
        Get the Redis connection instance.

        Returns:
            redis.Redis: Active Redis connection.
        """
        return self._connection

    def ping(self) -> bool:
        """
        Check if Redis server is available.

        Returns:
            bool: True if server responds, False otherwise.
        """
        try:
            return self._connection.ping()
        except redis.ConnectionError:
            return False

    def close(self) -> None:
        """Close the Redis connection."""
        if self._connection:
            self._connection.close()
            RedisClient._connection = None
            RedisClient._instance = None


def get_redis_client() -> RedisClient:
    """
    Factory function to get Redis client instance.

    Returns:
        RedisClient: Singleton Redis client instance.
    """
    return RedisClient()


if __name__ == "__main__":
    # Quick connection test
    client = get_redis_client()

    if client.ping():
        print("✓ Successfully connected to Redis!")
        print(f"  Host: {os.getenv('REDIS_HOST', 'localhost')}")
        print(f"  Port: {os.getenv('REDIS_PORT', 6379)}")
    else:
        print("✗ Failed to connect to Redis")
        print("  Make sure Redis server is running")

