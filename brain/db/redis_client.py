import os
import json
import logging
from typing import Optional, Any
import redis.asyncio as redis

logger = logging.getLogger(__name__)

class RedisClient:
    client: Optional[redis.Redis] = None

    @classmethod
    async def connect(cls):
        if cls.client is None:
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
            try:
                cls.client = redis.from_url(redis_url, decode_responses=False)
                await cls.client.ping()
                logger.info(f"✅ Connected to Redis at {redis_url}")
            except Exception as e:
                logger.warning(f"⚠️ Redis connection failed: {e}. Falling back to in-memory store simulation if needed.")
                cls.client = None

    @classmethod
    async def close(cls):
        if cls.client:
            await cls.client.close()
            cls.client = None
            logger.info("🔒 Closed Redis connection")

    @classmethod
    async def set_json(cls, key: str, value: Any, ttl: int = 86400) -> bool:
        if not cls.client:
            return False
        try:
            data = json.dumps(value)
            await cls.client.set(key, data, ex=ttl)
            return True
        except Exception as e:
            logger.error(f"Error writing key {key} to Redis: {e}")
            return False

    @classmethod
    async def get_json(cls, key: str) -> Optional[Any]:
        if not cls.client:
            return None
        try:
            data = await cls.client.get(key)
            if data:
                return json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
            return None
        except Exception as e:
            logger.error(f"Error reading key {key} from Redis: {e}")
            return None

    @classmethod
    async def set_bytes(cls, key: str, value: bytes, ttl: int = 86400) -> bool:
        if not cls.client:
            return False
        try:
            await cls.client.set(key, value, ex=ttl)
            return True
        except Exception as e:
            logger.error(f"Error setting bytes for key {key}: {e}")
            return False

    @classmethod
    async def get_bytes(cls, key: str) -> Optional[bytes]:
        if not cls.client:
            return None
        try:
            data = await cls.client.get(key)
            return data if isinstance(data, bytes) else None
        except Exception as e:
            logger.error(f"Error getting bytes for key {key}: {e}")
            return None

    @classmethod
    async def delete(cls, key: str) -> bool:
        if not cls.client:
            return False
        try:
            await cls.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting key {key}: {e}")
            return False
