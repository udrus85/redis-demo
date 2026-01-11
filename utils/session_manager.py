"""
Session Manager Module

Provides session storage and management using Redis.
"""

import json
import secrets
import time
from typing import Any, Dict, Optional
import redis

import sys
sys.path.append('..')
from redis_client import get_redis_client


class SessionManager:
    """
    Redis-based session manager.

    Provides secure session storage with features:
    - Automatic session ID generation
    - Configurable expiration
    - Session data storage
    - Session invalidation
    """

    DEFAULT_TTL = 86400  # 24 hours
    SESSION_ID_LENGTH = 32

    def __init__(self, prefix: str = "session"):
        """
        Initialize session manager.

        Args:
            prefix: Prefix for session keys.
        """
        self.client = get_redis_client()
        self.redis = self.client.connection
        self.prefix = prefix

    def _make_key(self, session_id: str) -> str:
        """Generate the full session key."""
        return f"{self.prefix}:{session_id}"

    def _generate_session_id(self) -> str:
        """Generate a cryptographically secure session ID."""
        return secrets.token_hex(self.SESSION_ID_LENGTH)

    def create(
        self,
        user_id: str,
        data: Optional[Dict[str, Any]] = None,
        ttl: Optional[int] = None
    ) -> str:
        """
        Create a new session.

        Args:
            user_id: The user identifier.
            data: Additional session data.
            ttl: Session lifetime in seconds.

        Returns:
            str: The new session ID.

        Example:
            >>> manager = SessionManager()
            >>> session_id = manager.create("user:123", {"role": "admin"})
            >>> print(session_id)
            'a1b2c3d4e5f6...'
        """
        session_id = self._generate_session_id()
        key = self._make_key(session_id)

        session_data = {
            "user_id": user_id,
            "created_at": time.time(),
            "last_activity": time.time(),
            "data": data or {}
        }

        try:
            self.redis.setex(
                key,
                ttl or self.DEFAULT_TTL,
                json.dumps(session_data)
            )
            return session_id
        except redis.RedisError as e:
            print(f"Session creation error: {e}")
            raise

    def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session data.

        Args:
            session_id: The session ID.

        Returns:
            Session data dict or None if not found/expired.
        """
        key = self._make_key(session_id)

        try:
            data = self.redis.get(key)
            if data:
                return json.loads(data.decode('utf-8'))
            return None
        except (redis.RedisError, json.JSONDecodeError) as e:
            print(f"Session get error: {e}")
            return None

    def get_user_id(self, session_id: str) -> Optional[str]:
        """
        Get just the user ID from a session.

        Args:
            session_id: The session ID.

        Returns:
            User ID or None if session not found.
        """
        session = self.get(session_id)
        return session.get("user_id") if session else None

    def update(
        self,
        session_id: str,
        data: Dict[str, Any],
        refresh_ttl: bool = True
    ) -> bool:
        """
        Update session data.

        Args:
            session_id: The session ID.
            data: Data to merge into session.
            refresh_ttl: Whether to refresh the TTL.

        Returns:
            bool: True if session was updated.
        """
        key = self._make_key(session_id)

        try:
            # Get current session
            current = self.get(session_id)
            if not current:
                return False

            # Update data
            current["data"].update(data)
            current["last_activity"] = time.time()

            # Get current TTL
            if refresh_ttl:
                ttl = self.DEFAULT_TTL
            else:
                ttl = self.redis.ttl(key)
                if ttl < 0:
                    ttl = self.DEFAULT_TTL

            # Save updated session
            self.redis.setex(key, ttl, json.dumps(current))
            return True

        except redis.RedisError as e:
            print(f"Session update error: {e}")
            return False

    def touch(self, session_id: str, ttl: Optional[int] = None) -> bool:
        """
        Refresh session TTL without changing data.

        Args:
            session_id: The session ID.
            ttl: New TTL in seconds (uses default if not specified).

        Returns:
            bool: True if session was refreshed.
        """
        key = self._make_key(session_id)

        try:
            if self.redis.exists(key):
                self.redis.expire(key, ttl or self.DEFAULT_TTL)
                return True
            return False
        except redis.RedisError as e:
            print(f"Session touch error: {e}")
            return False

    def destroy(self, session_id: str) -> bool:
        """
        Destroy/invalidate a session.

        Args:
            session_id: The session ID.

        Returns:
            bool: True if session was destroyed.
        """
        key = self._make_key(session_id)

        try:
            return self.redis.delete(key) > 0
        except redis.RedisError as e:
            print(f"Session destroy error: {e}")
            return False

    def exists(self, session_id: str) -> bool:
        """
        Check if a session exists and is valid.

        Args:
            session_id: The session ID.

        Returns:
            bool: True if session exists.
        """
        key = self._make_key(session_id)

        try:
            return self.redis.exists(key) > 0
        except redis.RedisError:
            return False

    def get_ttl(self, session_id: str) -> int:
        """
        Get remaining TTL for a session.

        Args:
            session_id: The session ID.

        Returns:
            int: Remaining seconds, -2 if doesn't exist, -1 if no TTL.
        """
        key = self._make_key(session_id)

        try:
            return self.redis.ttl(key)
        except redis.RedisError:
            return -2

    def destroy_all_for_user(self, user_id: str) -> int:
        """
        Destroy all sessions for a user.

        Useful for "logout everywhere" functionality.

        Args:
            user_id: The user ID.

        Returns:
            int: Number of sessions destroyed.

        Note:
            This scans all session keys, which may be slow
            with many sessions. Consider maintaining a user->sessions
            index for better performance.
        """
        pattern = f"{self.prefix}:*"
        destroyed = 0

        try:
            for key in self.redis.scan_iter(match=pattern):
                data = self.redis.get(key)
                if data:
                    session = json.loads(data.decode('utf-8'))
                    if session.get("user_id") == user_id:
                        self.redis.delete(key)
                        destroyed += 1
            return destroyed
        except redis.RedisError as e:
            print(f"Session destroy all error: {e}")
            return destroyed

    def set_data(self, session_id: str, key: str, value: Any) -> bool:
        """
        Set a single data key in the session.

        Args:
            session_id: The session ID.
            key: Data key to set.
            value: Value to set.

        Returns:
            bool: True if successful.
        """
        return self.update(session_id, {key: value})

    def get_data(self, session_id: str, key: str, default: Any = None) -> Any:
        """
        Get a single data key from the session.

        Args:
            session_id: The session ID.
            key: Data key to get.
            default: Default value if not found.

        Returns:
            The value or default.
        """
        session = self.get(session_id)
        if session and "data" in session:
            return session["data"].get(key, default)
        return default

