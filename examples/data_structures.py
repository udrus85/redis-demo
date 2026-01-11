"""
Data Structures Example

Demonstrates Redis Lists, Hashes, and Sets with practical examples.
"""

import sys
sys.path.append('..')

from crud.list_operations import ListOperations
from crud.hash_operations import HashOperations
from crud.set_operations import SetOperations


def demo_lists():
    """Demonstrate list operations."""
    print("\n" + "=" * 50)
    print("LISTS - Message Queue Example")
    print("=" * 50)

    ops = ListOperations()
    queue_key = "demo:task_queue"

    # Clear any existing data
    ops.redis.delete(queue_key)

    # Producer: Add tasks to queue
    print("\n📥 Producer adding tasks:")
    tasks = ["send_email:user1", "process_image:123", "generate_report:weekly"]
    for task in tasks:
        ops.push_right(queue_key, task)
        print(f"   Added: {task}")

    print(f"\n📊 Queue length: {ops.length(queue_key)}")
    print(f"📋 All tasks: {ops.get_all(queue_key)}")

    # Consumer: Process tasks
    print("\n📤 Consumer processing tasks:")
    while ops.length(queue_key) > 0:
        task = ops.pop_left(queue_key)
        print(f"   Processing: {task}")

    print(f"\n✅ Queue is empty: {ops.length(queue_key) == 0}")

    # Activity feed example
    print("\n" + "-" * 40)
    print("Activity Feed Example")
    print("-" * 40)

    feed_key = "demo:activity:user1"
    ops.redis.delete(feed_key)

    # Add activities (newest first with lpush)
    activities = [
        "Liked photo #123",
        "Commented on post #456",
        "Followed @alice",
        "Shared article #789"
    ]

    for activity in activities:
        ops.push_left(feed_key, activity)

    # Get recent 3 activities
    recent = ops.get_range(feed_key, 0, 2)
    print(f"Recent 3 activities: {recent}")

    # Keep only last 3
    ops.trim(feed_key, 0, 2)
    print(f"After trim: {ops.get_all(feed_key)}")

    # Cleanup
    ops.redis.delete(feed_key)


def demo_hashes():
    """Demonstrate hash operations."""
    print("\n" + "=" * 50)
    print("HASHES - User Profile Example")
    print("=" * 50)

    ops = HashOperations()
    user_key = "demo:user:1001"

    # Clear any existing data
    ops.redis.delete(user_key)

    # Create user profile
    print("\n👤 Creating user profile:")
    ops.set_many(user_key, {
        "username": "alice_dev",
        "email": "alice@example.com",
        "name": "Alice Johnson",
        "age": "28",
        "country": "USA",
        "login_count": "0",
        "balance": "100.50"
    })
    print("   User profile created!")

    # Read single field
    print(f"\n📧 Email: {ops.get_field(user_key, 'email')}")

    # Read multiple fields
    fields = ops.get_many(user_key, "username", "name", "country")
    print(f"📋 Selected fields: {fields}")

    # Read all
    print(f"\n📄 Full profile:")
    for key, value in ops.get_all(user_key).items():
        print(f"   {key}: {value}")

    # Update: increment login count
    print("\n🔄 User logged in (incrementing counter):")
    new_count = ops.increment(user_key, "login_count")
    print(f"   Login count: {new_count}")

    # Update: add balance
    print("\n💰 Adding $25.75 to balance:")
    new_balance = ops.increment_float(user_key, "balance", 25.75)
    print(f"   New balance: ${new_balance}")

    # Check field existence
    print(f"\n❓ Has 'phone' field: {ops.exists(user_key, 'phone')}")

    # Add field only if not exists
    ops.set_if_not_exists(user_key, "status", "active")
    print(f"✓ Added status: {ops.get_field(user_key, 'status')}")

    # Get all field names
    print(f"\n🔑 All fields: {ops.get_keys(user_key)}")
    print(f"📊 Number of fields: {ops.length(user_key)}")

    # Delete specific field
    ops.delete_fields(user_key, "age")
    print(f"\n🗑️ Deleted 'age' field")

    # Cleanup
    ops.redis.delete(user_key)


def demo_sets():
    """Demonstrate set operations."""
    print("\n" + "=" * 50)
    print("SETS - Social Network Example")
    print("=" * 50)

    ops = SetOperations()

    # Setup: followers for two users
    alice_followers = "demo:followers:alice"
    bob_followers = "demo:followers:bob"

    # Clear any existing data
    ops.redis.delete(alice_followers, bob_followers)

    # Add followers
    print("\n👥 Setting up followers:")
    ops.add(alice_followers, "charlie", "dave", "eve", "frank", "grace")
    ops.add(bob_followers, "charlie", "dave", "henry", "ivy", "jack")

    print(f"   Alice's followers: {ops.members(alice_followers)}")
    print(f"   Bob's followers: {ops.members(bob_followers)}")

    # Set operations
    print("\n📊 Set Operations:")

    # Common followers (intersection)
    common = ops.intersection(alice_followers, bob_followers)
    print(f"   Common followers: {common}")

    # All unique followers (union)
    all_followers = ops.union(alice_followers, bob_followers)
    print(f"   All unique followers: {all_followers}")

    # Alice's unique followers (difference)
    alice_only = ops.difference(alice_followers, bob_followers)
    print(f"   Only follow Alice: {alice_only}")

    # Check membership
    print(f"\n❓ Is 'charlie' following Alice? {ops.is_member(alice_followers, 'charlie')}")
    print(f"❓ Is 'henry' following Alice? {ops.is_member(alice_followers, 'henry')}")

    # Random followers
    print(f"\n🎲 Random follower of Alice: {ops.get_random(alice_followers, 1)}")

    # Tags example
    print("\n" + "-" * 40)
    print("Tags Example")
    print("-" * 40)

    post1_tags = "demo:tags:post:1"
    post2_tags = "demo:tags:post:2"

    ops.redis.delete(post1_tags, post2_tags)

    ops.add(post1_tags, "python", "redis", "database", "tutorial")
    ops.add(post2_tags, "python", "fastapi", "api", "tutorial")

    print(f"Post 1 tags: {ops.members(post1_tags)}")
    print(f"Post 2 tags: {ops.members(post2_tags)}")
    print(f"Common tags: {ops.intersection(post1_tags, post2_tags)}")

    # Cleanup
    ops.redis.delete(alice_followers, bob_followers, post1_tags, post2_tags)


def main():
    """Run all data structure demos."""
    print("=" * 50)
    print("Redis Data Structures Demo")
    print("=" * 50)

    demo_lists()
    demo_hashes()
    demo_sets()

    print("\n" + "=" * 50)
    print("✅ All demos completed successfully!")
    print("=" * 50)


if __name__ == "__main__":
    main()

