# Redis Demo Project

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Redis](https://img.shields.io/badge/Redis-7.0+-red.svg)](https://redis.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A comprehensive Python project demonstrating Redis database operations, caching strategies, and practical use cases. This project showcases professional-level Redis integration patterns commonly used in production applications.

## 🚀 Features

- **Connection Management** - Singleton pattern with connection pooling
- **CRUD Operations** - Full Create, Read, Update, Delete for strings
- **Data Structures** - Lists, Hashes, and Sets with practical examples
- **Caching Decorator** - Automatic function result caching with TTL
- **Rate Limiting** - Multiple algorithms (Sliding Window, Token Bucket, Fixed Window)
- **Session Management** - Secure session storage with automatic expiration

## 📋 Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Usage Examples](#usage-examples)
- [Running Tests](#running-tests)
- [Docker Setup](#docker-setup)
- [API Reference](#api-reference)
- [Contributing](#contributing)
- [License](#license)

## Requirements

- Python 3.8+
- Redis Server 6.0+
- Docker (optional, for easy Redis setup)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/redis-demo.git
cd redis-demo
```

### 2. Create virtual environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env with your Redis configuration
```

### 5. Start Redis (using Docker)

```bash
docker-compose up -d
```

Or install Redis locally: [Redis Installation Guide](https://redis.io/docs/getting-started/installation/)

## Quick Start

### Basic Connection

```python
from redis_client import RedisClient

# Initialize client (singleton pattern)
client = RedisClient()

# Check connection
if client.ping():
    print("Connected to Redis!")

# Basic operations
client.connection.set("hello", "world")
value = client.connection.get("hello")
print(value.decode())  # "world"
```

### String Operations

```python
from crud import StringOperations

ops = StringOperations()

# Set with TTL
ops.set("session:abc", "user_data", ttl=3600)

# Get with default
value = ops.get("missing_key", default="not found")

# Increment counters
ops.set("views", 0)
ops.increment("views")      # 1
ops.increment("views", 10)  # 11
```

### Caching Decorator

```python
from cache import cached

@cached(ttl=300)  # Cache for 5 minutes
def expensive_database_query(user_id: int) -> dict:
    # This result will be cached
    return fetch_from_database(user_id)

# First call: executes function, caches result
result = expensive_database_query(123)

# Second call: returns cached result instantly
result = expensive_database_query(123)

# Clear cache
expensive_database_query.cache_clear()
```

### Rate Limiting

```python
from utils import RateLimiter

limiter = RateLimiter()

# Check if action is allowed
allowed, info = limiter.is_allowed(
    identifier="user:123",
    action="api_request",
    max_requests=100,
    window_seconds=60
)

if allowed:
    process_request()
else:
    return f"Rate limited. Retry after {info['retry_after']}s", 429
```

### Session Management

```python
from utils import SessionManager

sessions = SessionManager()

# Create session on login
session_id = sessions.create(
    user_id="user:456",
    data={"role": "admin", "permissions": ["read", "write"]}
)

# Validate session
if sessions.exists(session_id):
    user_id = sessions.get_user_id(session_id)
    
# Update session data
sessions.set_data(session_id, "last_page", "/dashboard")

# Logout
sessions.destroy(session_id)

# Logout everywhere
sessions.destroy_all_for_user("user:456")
```

## Project Structure

```
redis-demo/
├── redis_client.py          # Redis connection manager
├── requirements.txt         # Python dependencies
├── docker-compose.yml       # Docker setup for Redis
├── pytest.ini              # Pytest configuration
├── .env.example            # Environment template
├── .gitignore              # Git ignore rules
│
├── crud/                   # CRUD operations
│   ├── __init__.py
│   ├── string_operations.py
│   ├── list_operations.py
│   ├── hash_operations.py
│   └── set_operations.py
│
├── cache/                  # Caching utilities
│   ├── __init__.py
│   └── cache_manager.py
│
├── utils/                  # Utility modules
│   ├── __init__.py
│   ├── rate_limiter.py
│   └── session_manager.py
│
├── examples/               # Usage examples
│   ├── __init__.py
│   ├── basic_crud.py
│   ├── data_structures.py
│   ├── caching_demo.py
│   └── practical_examples.py
│
└── tests/                  # Unit tests
    ├── __init__.py
    ├── test_string_operations.py
    ├── test_cache.py
    ├── test_rate_limiter.py
    └── test_session.py
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_cache.py

# Run specific test
pytest tests/test_cache.py::TestCacheManager::test_set_value
```

## Docker Setup

### Start Redis

```bash
# Start Redis and Redis Commander (web UI)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Access Redis Commander

Open http://localhost:8081 in your browser to view and manage Redis data.

### Connect to Redis CLI

```bash
docker exec -it redis-demo redis-cli
```

## API Reference

### StringOperations

| Method | Description |
|--------|-------------|
| `set(key, value, ttl=None)` | Set a string value |
| `get(key, default=None)` | Get a string value |
| `update(key, value)` | Update existing key |
| `delete(*keys)` | Delete one or more keys |
| `exists(key)` | Check if key exists |
| `increment(key, amount=1)` | Increment numeric value |
| `decrement(key, amount=1)` | Decrement numeric value |

### ListOperations

| Method | Description |
|--------|-------------|
| `push_left(key, *values)` | Push to head of list |
| `push_right(key, *values)` | Push to tail of list |
| `pop_left(key)` | Pop from head |
| `pop_right(key)` | Pop from tail |
| `get_range(key, start, end)` | Get range of elements |
| `length(key)` | Get list length |

### HashOperations

| Method | Description |
|--------|-------------|
| `set_field(key, field, value)` | Set single field |
| `set_many(key, mapping)` | Set multiple fields |
| `get_field(key, field)` | Get single field |
| `get_all(key)` | Get all fields |
| `delete_fields(key, *fields)` | Delete fields |
| `increment(key, field, amount)` | Increment field |

### SetOperations

| Method | Description |
|--------|-------------|
| `add(key, *values)` | Add members |
| `remove(key, *values)` | Remove members |
| `members(key)` | Get all members |
| `is_member(key, value)` | Check membership |
| `union(*keys)` | Union of sets |
| `intersection(*keys)` | Intersection of sets |
| `difference(key, *other_keys)` | Difference of sets |

### RateLimiter

| Method | Description |
|--------|-------------|
| `is_allowed(id, action, max_req, window)` | Check if allowed |
| `get_usage(id, action, window)` | Get current usage |
| `reset(id, action)` | Reset rate limit |

### SessionManager

| Method | Description |
|--------|-------------|
| `create(user_id, data, ttl)` | Create session |
| `get(session_id)` | Get session data |
| `update(session_id, data)` | Update session |
| `touch(session_id, ttl)` | Refresh TTL |
| `destroy(session_id)` | Delete session |
| `destroy_all_for_user(user_id)` | Delete all user sessions |

## Use Cases

### 1. API Rate Limiting
Protect your API from abuse with configurable rate limits per user, IP, or endpoint.

### 2. Session Storage
Store user sessions with automatic expiration, supporting "logout everywhere" functionality.

### 3. Caching Layer
Cache expensive database queries or API calls to improve response times.

### 4. Real-time Features
Use lists for message queues, sets for online user tracking, hashes for user profiles.

### 5. Leaderboards
Use sorted sets (can be added) for real-time leaderboards and rankings.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Redis](https://redis.io/) - The open source, in-memory data store
- [redis-py](https://github.com/redis/redis-py) - Python Redis client
- [python-dotenv](https://github.com/theskumar/python-dotenv) - Environment variable management

