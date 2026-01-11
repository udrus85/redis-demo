"""
Caching Demo

Demonstrates the caching decorator and cache manager utilities.
"""

import time
import sys
sys.path.append('..')

from cache.cache_manager import CacheManager, cached


# Simulated expensive operations
def simulate_expensive_operation(duration: float = 1.0):
    """Simulate a slow operation."""
    time.sleep(duration)


@cached(ttl=60, prefix="demo_cache")
def fetch_user_data(user_id: int) -> dict:
    """
    Simulate fetching user data from a slow database.

    This function is decorated with @cached, so results
    are automatically cached in Redis.
    """
    print(f"   📡 Fetching user {user_id} from database...")
    simulate_expensive_operation(0.5)  # Simulate 500ms delay

    return {
        "id": user_id,
        "name": f"User {user_id}",
        "email": f"user{user_id}@example.com",
        "created_at": "2024-01-15"
    }


@cached(ttl=30, prefix="demo_cache")
def calculate_statistics(dataset: str, metric: str) -> dict:
    """
    Simulate expensive statistical calculation.
    """
    print(f"   🔢 Calculating {metric} for {dataset}...")
    simulate_expensive_operation(0.8)  # Simulate 800ms delay

    return {
        "dataset": dataset,
        "metric": metric,
        "value": 42.5,
        "samples": 10000
    }


@cached(ttl=120, prefix="api_cache")
def external_api_call(endpoint: str, params: str = "") -> dict:
    """
    Simulate calling an external API.
    """
    print(f"   🌐 Calling API: {endpoint}?{params}...")
    simulate_expensive_operation(1.0)  # Simulate 1 second delay

    return {
        "endpoint": endpoint,
        "status": "success",
        "data": {"result": "API response data"}
    }


def demo_cached_decorator():
    """Demonstrate the @cached decorator."""
    print("\n" + "=" * 50)
    print("@cached Decorator Demo")
    print("=" * 50)

    # First call - will be slow (not cached)
    print("\n1️⃣ First call (not cached):")
    start = time.time()
    result1 = fetch_user_data(123)
    elapsed = time.time() - start
    print(f"   Result: {result1}")
    print(f"   ⏱️ Time: {elapsed:.3f}s")

    # Second call - should be instant (cached)
    print("\n2️⃣ Second call (cached):")
    start = time.time()
    result2 = fetch_user_data(123)
    elapsed = time.time() - start
    print(f"   Result: {result2}")
    print(f"   ⏱️ Time: {elapsed:.3f}s (should be near 0)")

    # Different arguments - will be slow (different cache key)
    print("\n3️⃣ Different user (not cached):")
    start = time.time()
    result3 = fetch_user_data(456)
    elapsed = time.time() - start
    print(f"   Result: {result3}")
    print(f"   ⏱️ Time: {elapsed:.3f}s")

    # Multiple arguments
    print("\n4️⃣ Multiple arguments caching:")
    start = time.time()
    stats1 = calculate_statistics("sales_2024", "average")
    elapsed1 = time.time() - start
    print(f"   First call: {elapsed1:.3f}s")

    start = time.time()
    stats2 = calculate_statistics("sales_2024", "average")
    elapsed2 = time.time() - start
    print(f"   Cached call: {elapsed2:.3f}s")

    # Clear cache for a specific function
    print("\n5️⃣ Clearing function cache:")
    fetch_user_data.cache_clear()
    print("   Cache cleared!")

    start = time.time()
    fetch_user_data(123)
    elapsed = time.time() - start
    print(f"   After clear: {elapsed:.3f}s (slow again)")


def demo_cache_manager():
    """Demonstrate CacheManager class directly."""
    print("\n" + "=" * 50)
    print("CacheManager Direct Usage")
    print("=" * 50)

    cache = CacheManager(prefix="manual_cache")

    # Basic set/get
    print("\n1️⃣ Basic set/get:")
    cache.set("greeting", "Hello, Redis!", ttl=60)
    value = cache.get("greeting")
    print(f"   Stored and retrieved: {value}")

    # Caching complex objects
    print("\n2️⃣ Complex objects (JSON serialized):")
    user_data = {
        "id": 1,
        "name": "Alice",
        "roles": ["admin", "user"],
        "settings": {"theme": "dark", "notifications": True}
    }
    cache.set("user:1:full", user_data, ttl=120)
    retrieved = cache.get("user:1:full")
    print(f"   Stored: {user_data}")
    print(f"   Retrieved: {retrieved}")
    print(f"   Types match: {type(user_data) == type(retrieved)}")

    # get_or_set pattern
    print("\n3️⃣ get_or_set pattern:")

    def expensive_fetch():
        print("   (Computing value...)")
        return {"computed": True, "value": 100}

    # First call - computes
    result1 = cache.get_or_set("computed_value", expensive_fetch, ttl=60)
    print(f"   First: {result1}")

    # Second call - from cache
    result2 = cache.get_or_set("computed_value", expensive_fetch, ttl=60)
    print(f"   Second (no computation): {result2}")

    # Cache counters
    print("\n4️⃣ Cache counters:")
    cache.set("page_views", 0, ttl=300)
    for i in range(5):
        views = cache.increment("page_views")
        print(f"   View #{i+1}: total = {views}")

    # Check existence and delete
    print("\n5️⃣ Existence check and deletion:")
    print(f"   'greeting' exists: {cache.exists('greeting')}")
    cache.delete("greeting")
    print(f"   After delete: {cache.exists('greeting')}")

    # Cleanup
    cache.clear_prefix()
    print("\n✅ Cache cleared!")


def demo_performance_comparison():
    """Show performance improvement with caching."""
    print("\n" + "=" * 50)
    print("Performance Comparison")
    print("=" * 50)

    # Clear any existing cache
    external_api_call.cache_clear()

    num_calls = 5

    # Without effective caching (simulated)
    print(f"\n⏱️ {num_calls} API calls WITHOUT caching:")
    start = time.time()
    for i in range(num_calls):
        # Simulate uncached calls by using different params
        pass  # Would take 5+ seconds
    print(f"   Would take: ~{num_calls * 1.0:.1f}s")

    # With caching
    print(f"\n⏱️ {num_calls} API calls WITH caching:")
    start = time.time()
    for i in range(num_calls):
        external_api_call("/users", "limit=10")
    elapsed = time.time() - start
    print(f"   Actual time: {elapsed:.3f}s")
    print(f"   Speedup: ~{(num_calls * 1.0) / max(elapsed, 0.001):.0f}x faster!")

    # Cleanup
    external_api_call.cache_clear()


def main():
    """Run all caching demos."""
    print("=" * 50)
    print("Redis Caching Demo")
    print("=" * 50)

    demo_cached_decorator()
    demo_cache_manager()
    demo_performance_comparison()

    print("\n" + "=" * 50)
    print("✅ All caching demos completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()

