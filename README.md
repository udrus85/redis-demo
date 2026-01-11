# Redis Demo Project

A comprehensive Python project demonstrating Redis database operations, caching strategies, and practical use cases.

## Features

- Redis connection management
- Basic CRUD operations
- Data structures (Lists, Hashes, Sets)
- Caching decorator
- Rate limiting
- Session management

## Requirements

- Python 3.8+
- Redis Server

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/redis-demo.git
cd redis-demo
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your Redis configuration
```

## Quick Start

```python
from redis_client import RedisClient

# Initialize client
client = RedisClient()

# Basic operations
client.connection.set("key", "value")
value = client.connection.get("key")
print(value)  # b'value'
```

## License

MIT License

