"""
Practical Examples

Demonstrates rate limiting and session management with real-world scenarios.
"""

import time
import sys
sys.path.append('..')

from utils.rate_limiter import RateLimiter, TokenBucketLimiter, FixedWindowLimiter
from utils.session_manager import SessionManager


def demo_rate_limiting():
    """Demonstrate different rate limiting strategies."""
    print("\n" + "=" * 50)
    print("Rate Limiting Demo")
    print("=" * 50)

    # Sliding Window Rate Limiter
    print("\n1️⃣ Sliding Window Rate Limiter")
    print("-" * 40)

    limiter = RateLimiter()
    user_id = "demo_user_123"

    # Reset any existing limits
    limiter.reset(user_id, "api")

    print(f"Limit: 5 requests per 10 seconds\n")

    # Simulate API requests
    for i in range(7):
        allowed, info = limiter.is_allowed(
            identifier=user_id,
            action="api",
            max_requests=5,
            window_seconds=10
        )

        if allowed:
            print(f"Request {i+1}: ✅ Allowed (remaining: {info['remaining']})")
        else:
            print(f"Request {i+1}: ❌ Denied (retry after: {info['retry_after']:.1f}s)")

    # Show current usage
    usage = limiter.get_usage(user_id, "api", window_seconds=10)
    print(f"\nCurrent usage: {usage} requests in window")

    # Token Bucket Limiter
    print("\n2️⃣ Token Bucket Rate Limiter")
    print("-" * 40)

    bucket = TokenBucketLimiter()
    client_ip = "192.168.1.100"

    print("Bucket: 5 tokens, refills 1 token/second")
    print("Simulating burst traffic...\n")

    # Burst of requests
    for i in range(7):
        success, remaining = bucket.consume(
            identifier=client_ip,
            tokens=1,
            bucket_size=5,
            refill_rate=1.0
        )

        status = "✅" if success else "❌"
        print(f"Request {i+1}: {status} (tokens left: {remaining})")

    # Wait and try again
    print("\nWaiting 2 seconds for refill...")
    time.sleep(2)

    success, remaining = bucket.consume(client_ip, 1, 5, 1.0)
    print(f"After wait: {'✅' if success else '❌'} (tokens: {remaining})")

    # Fixed Window Limiter
    print("\n3️⃣ Fixed Window Rate Limiter")
    print("-" * 40)

    fixed = FixedWindowLimiter()
    endpoint = "/api/search"

    print("Limit: 3 requests per 5-second window\n")

    for i in range(5):
        allowed, count = fixed.is_allowed(
            identifier=f"{endpoint}:{user_id}",
            max_requests=3,
            window_seconds=5
        )

        status = "✅" if allowed else "❌"
        print(f"Request {i+1}: {status} (count in window: {count})")


def demo_login_protection():
    """Demonstrate rate limiting for login attempts."""
    print("\n" + "=" * 50)
    print("Login Protection Demo")
    print("=" * 50)

    limiter = RateLimiter()

    # Simulate failed login attempts
    username = "alice@example.com"

    # Reset any existing limits
    limiter.reset(username, "login")

    print(f"\nProtecting login for: {username}")
    print("Limit: 3 attempts per 60 seconds\n")

    attempts = [
        ("password123", False),
        ("letmein", False),
        ("alice2024", False),
        ("correct_password", True),  # This should be blocked
    ]

    for password, is_correct in attempts:
        allowed, info = limiter.is_allowed(
            identifier=username,
            action="login",
            max_requests=3,
            window_seconds=60
        )

        if not allowed:
            print(f"🔒 Login BLOCKED - too many attempts")
            print(f"   Retry after: {info['retry_after']:.0f} seconds")
            break

        if is_correct:
            print(f"✅ Login successful with '{password[:3]}...'")
            limiter.reset(username, "login")  # Reset on success
        else:
            print(f"❌ Failed attempt with '{password[:3]}...' ({info['remaining']} attempts left)")


def demo_session_management():
    """Demonstrate session storage and management."""
    print("\n" + "=" * 50)
    print("Session Management Demo")
    print("=" * 50)

    manager = SessionManager()

    # Create session (simulating login)
    print("\n1️⃣ User Login - Creating Session")
    print("-" * 40)

    session_id = manager.create(
        user_id="user:456",
        data={
            "username": "bob_smith",
            "role": "admin",
            "permissions": ["read", "write", "delete"]
        },
        ttl=3600  # 1 hour
    )

    print(f"Session created!")
    print(f"Session ID: {session_id[:16]}...{session_id[-8:]}")

    # Get session data
    print("\n2️⃣ Reading Session Data")
    print("-" * 40)

    session = manager.get(session_id)
    print(f"User ID: {session['user_id']}")
    print(f"Created: {time.ctime(session['created_at'])}")
    print(f"Data: {session['data']}")
    print(f"TTL remaining: {manager.get_ttl(session_id)} seconds")

    # Update session
    print("\n3️⃣ Updating Session")
    print("-" * 40)

    manager.set_data(session_id, "last_page", "/dashboard")
    manager.set_data(session_id, "cart_items", 3)

    last_page = manager.get_data(session_id, "last_page")
    cart = manager.get_data(session_id, "cart_items")
    print(f"Added: last_page = {last_page}")
    print(f"Added: cart_items = {cart}")

    # Touch session (refresh TTL)
    print("\n4️⃣ Refreshing Session TTL")
    print("-" * 40)

    old_ttl = manager.get_ttl(session_id)
    manager.touch(session_id, ttl=7200)  # Extend to 2 hours
    new_ttl = manager.get_ttl(session_id)

    print(f"TTL before: {old_ttl}s")
    print(f"TTL after:  {new_ttl}s")

    # Create another session for same user
    print("\n5️⃣ Multiple Sessions (different devices)")
    print("-" * 40)

    session_id_2 = manager.create(
        user_id="user:456",
        data={"device": "mobile"},
        ttl=3600
    )

    print(f"Session 1 (desktop): {session_id[:16]}...")
    print(f"Session 2 (mobile):  {session_id_2[:16]}...")

    # Validate session
    print("\n6️⃣ Session Validation")
    print("-" * 40)

    print(f"Session 1 valid: {manager.exists(session_id)}")
    print(f"Session 2 valid: {manager.exists(session_id_2)}")
    print(f"Fake session valid: {manager.exists('fake_session_id')}")

    # Logout - destroy session
    print("\n7️⃣ Logout - Destroying Session")
    print("-" * 40)

    manager.destroy(session_id)
    print(f"Session 1 destroyed")
    print(f"Session 1 still valid: {manager.exists(session_id)}")
    print(f"Session 2 still valid: {manager.exists(session_id_2)}")

    # Logout everywhere
    print("\n8️⃣ Logout Everywhere")
    print("-" * 40)

    # Create a few more sessions
    manager.create("user:456", {"device": "tablet"})
    manager.create("user:456", {"device": "laptop"})

    destroyed = manager.destroy_all_for_user("user:456")
    print(f"Destroyed {destroyed} sessions for user:456")


def demo_api_middleware():
    """Demonstrate how rate limiting works in an API context."""
    print("\n" + "=" * 50)
    print("API Middleware Pattern")
    print("=" * 50)

    limiter = RateLimiter()
    sessions = SessionManager()

    def api_request(session_id: str, endpoint: str):
        """Simulate an API request with auth and rate limiting."""
        print(f"\n📡 Request: {endpoint}")

        # 1. Validate session
        user_id = sessions.get_user_id(session_id)
        if not user_id:
            print("   ❌ 401 Unauthorized - Invalid session")
            return 401

        print(f"   ✓ Authenticated as {user_id}")

        # 2. Check rate limit
        allowed, info = limiter.is_allowed(
            identifier=user_id,
            action="api",
            max_requests=10,
            window_seconds=60
        )

        if not allowed:
            print(f"   ❌ 429 Too Many Requests")
            print(f"   Retry-After: {info['retry_after']:.0f}s")
            return 429

        print(f"   ✓ Rate limit OK ({info['remaining']} remaining)")

        # 3. Process request
        print(f"   ✓ 200 OK - Request processed")

        # 4. Refresh session
        sessions.touch(session_id)

        return 200

    # Setup: create a session
    print("\nSetup: Creating user session...")
    session_id = sessions.create("user:789", {"role": "user"})
    limiter.reset("user:789", "api")

    # Simulate requests
    print("\nSimulating API requests:")

    endpoints = [
        "/api/users/me",
        "/api/orders",
        "/api/products",
        "/api/cart",
    ]

    for endpoint in endpoints:
        api_request(session_id, endpoint)

    # Test with invalid session
    api_request("invalid_session", "/api/secret")

    # Cleanup
    sessions.destroy(session_id)


def main():
    """Run all practical examples."""
    print("=" * 50)
    print("Practical Redis Examples")
    print("=" * 50)

    demo_rate_limiting()
    demo_login_protection()
    demo_session_management()
    demo_api_middleware()

    print("\n" + "=" * 50)
    print("✅ All practical examples completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()

