from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorGridFSBucket
from pymongo import IndexModel
import os

class MongoDB:
    client: AsyncIOMotorClient = None
    fs: AsyncIOMotorGridFSBucket = None
    
    @classmethod
    async def connect_db(cls):
        """Connect to MongoDB with error handling"""
        try:
            uri = os.getenv("MONGODB_URI")
            if not uri:
                raise ValueError("MONGODB_URI not set")
            
            cls.client = AsyncIOMotorClient(
                uri,
                serverSelectionTimeoutMS=5000,
            )
            
            # Verify connection
            await cls.client.admin.command('ping')
            print("MongoDB ping successful")
            
            # Create indexes
            db = cls.client[os.getenv("DB_NAME", "interview_db")]
            
            # Initialize GridFS
            cls.fs = AsyncIOMotorGridFSBucket(db, bucket_name="audio_responses")
            
            collection = db["interview_evaluations"]
            session_collection = db["interview_sessions"]
            
            # Index for session status tracking
            await session_collection.create_index([("sessionId", 1)], unique=True)
            await session_collection.create_index([("status", 1)])
            
            indexes = [
                IndexModel([("sessionId", 1)], unique=True),
                IndexModel([("username", 1), ("createdAt", -1)]),
                IndexModel([("role", 1)]),
                IndexModel([("overall_percent", -1)]),
                IndexModel([("createdAt", -1)]),
            ]
            
            await collection.create_indexes(indexes)
            print(f"Created {len(indexes)} indexes")
            
        except Exception as e:
            print(f"MongoDB connection failed: {e}")
            cls.client = None   # FIX: don't leave a dead client behind (health check / get_db would think Mongo is up)
            raise
    
    @classmethod
    async def close_db(cls):
        if cls.client:
            cls.client.close()
            print("🔒 MongoDB closed")
    
    @classmethod
    def get_fs(cls):
        if not cls.fs:
            raise RuntimeError("GridFS not initialized")
        return cls.fs

    @classmethod
    def get_db(cls):
        if not cls.client:
            raise RuntimeError("MongoDB not connected")
        return cls.client[os.getenv("DB_NAME", "interview_db")]