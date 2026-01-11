"""
Basic CRUD Example

Demonstrates basic Create, Read, Update, Delete operations with Redis strings.
"""

import sys
sys.path.append('..')

from crud.string_operations import StringOperations


def main():
    """Run basic CRUD examples."""
    print("=" * 50)
    print("Redis String CRUD Operations Demo")
    print("=" * 50)

    # Initialize operations
    ops = StringOperations()

    # CREATE - Setting values
    print("\n1. CREATE Operations")
    print("-" * 30)

    # Simple set
    ops.set("user:1:name", "Alice Johnson")
    print("✓ Set user:1:name = 'Alice Johnson'")

    # Set with TTL (expires in 60 seconds)
    ops.set("session:token123", "user_data_here", ttl=60)
    print("✓ Set session:token123 with 60s TTL")

    # Set only if not exists (NX)
    result = ops.set("user:1:name", "Bob", nx=True)
    print(f"✓ Set with NX (should fail): {result}")

    # Numeric value
    ops.set("page:home:views", 0)
    print("✓ Set page:home:views = 0")

    # READ - Getting values
    print("\n2. READ Operations")
    print("-" * 30)

    name = ops.get("user:1:name")
    print(f"✓ Get user:1:name = '{name}'")

    # Get with default
    email = ops.get("user:1:email", default="not set")
    print(f"✓ Get user:1:email (with default) = '{email}'")

    # Check existence
    exists = ops.exists("user:1:name")
    print(f"✓ Exists user:1:name = {exists}")

    # Get TTL
    ttl = ops.get_ttl("session:token123")
    print(f"✓ TTL of session:token123 = {ttl} seconds")

    # UPDATE Operations
    print("\n3. UPDATE Operations")
    print("-" * 30)

    # Simple update
    ops.update("user:1:name", "Alice Smith")
    print("✓ Updated user:1:name to 'Alice Smith'")

    # Verify update
    new_name = ops.get("user:1:name")
    print(f"✓ Verified: user:1:name = '{new_name}'")

    # Increment counter
    ops.increment("page:home:views")
    ops.increment("page:home:views", 10)
    views = ops.get("page:home:views")
    print(f"✓ Incremented views: {views}")

    # Append to string
    ops.set("log:entry", "Start")
    ops.append("log:entry", " -> Middle")
    ops.append("log:entry", " -> End")
    log = ops.get("log:entry")
    print(f"✓ Appended string: '{log}'")

    # Get and Set (atomic)
    old_value = ops.get_set("user:1:name", "Alice Williams")
    print(f"✓ GetSet: old='{old_value}', new='{ops.get('user:1:name')}'")

    # DELETE Operations
    print("\n4. DELETE Operations")
    print("-" * 30)

    # Delete single key
    deleted = ops.delete("log:entry")
    print(f"✓ Deleted log:entry: {deleted} key(s)")

    # Delete multiple keys
    deleted = ops.delete("user:1:name", "page:home:views", "session:token123")
    print(f"✓ Deleted multiple keys: {deleted} key(s)")

    # Verify deletion
    exists = ops.exists("user:1:name")
    print(f"✓ Exists user:1:name after delete: {exists}")

    print("\n" + "=" * 50)
    print("Demo completed successfully!")
    print("=" * 50)


if __name__ == "__main__":
    main()

