# services/evaluation_service.py

from typing import Dict, List, Optional
from datetime import datetime
from bson import ObjectId

from db.mongodb import MongoDB


class EvaluationService:
    """
    Service layer for handling interview evaluation persistence and retrieval.
    """

    COLLECTION_NAME = "ai_usages"

    # ---------------------------
    # CREATE
    # ---------------------------
    @staticmethod
    async def save_evaluation(
        username: str,
        session_id: str,
        role: str,
        result: Dict,
        userId:str,
        mockTestId:str,
        maxViolationsAllowed:int,
        violationsDone:int,
    ) -> str:
        """
        Save interview evaluation to MongoDB.

        Returns:
            str: Inserted document ID
        """
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        evaluation_doc = {
            "username": username,
            "sessionId": session_id,
            "role": role,
            "user":ObjectId(userId),
            "scheduledMockTestId": ObjectId(mockTestId),

            # Core evaluation blocks
            "technical_evaluation": result.get("technical_evaluation", {
                "average_score": 0,
                "answers": []
            }),
            "hr_evaluation": result.get("hr_evaluation", {
                "average_score": 0,
                "answers": []
            }),
            
            "maxViolationsAllowed": maxViolationsAllowed,
            "violationsDone": violationsDone,

            # Overall scoring
            "overall_score": result.get("overall_score", 0),
            "overall_percent": result.get("overall_percent", 0),

            # Feedback sections
            "performance_summary": result.get("performance_summary", ""),
            "strengths": result.get("strengths", []),
            "technical_feedback": result.get("technical_feedback", []),
            "hr_behavioral_feedback": result.get("hr_behavioral_feedback", []),
            "communication_feedback": result.get("communication_feedback", []),
            "tips_to_improve": result.get("tips_to_improve", []),
            "areas_for_improvement": result.get("areas_for_improvement", []),
            "tips_to_enhance_knowledge": result.get("tips_to_enhance_knowledge", []),

            # Timestamps
            "updatedAt": datetime.utcnow()
        }

        # Use upsert so re-processing the same session overwrites the old result
        # instead of crashing with a duplicate key error
        result_doc = await collection.update_one(
            {"sessionId": session_id},
            {
                "$set":  evaluation_doc,
                "$setOnInsert": {"createdAt": datetime.utcnow()}
            },
            upsert=True
        )
        upserted_id = result_doc.upserted_id
        return str(upserted_id) if upserted_id else session_id

    # ---------------------------
    # READ
    # ---------------------------
    @staticmethod
    async def get_evaluation_by_session(session_id: str) -> Optional[Dict]:
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        result = await collection.find_one({"sessionId": session_id})

        if result:
            result["_id"] = str(result["_id"])

        return result

    @staticmethod
    async def get_user_evaluations(
        username: str,
        skip: int = 0,
        limit: int = 10
    ) -> List[Dict]:
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        cursor = (
            collection.find({"username": username})
            .sort("createdAt", -1)
            .skip(skip)
            .limit(limit)
        )

        results = await cursor.to_list(length=limit)

        for doc in results:
            doc["_id"] = str(doc["_id"])

        return results

    @staticmethod
    async def get_evaluation_by_id(evaluation_id: str) -> Optional[Dict]:
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        result = await collection.find_one({"_id": ObjectId(evaluation_id)})

        if result:
            result["_id"] = str(result["_id"])

        return result

    # ---------------------------
    # UPDATE
    # ---------------------------
    @staticmethod
    async def update_evaluation(session_id: str, updates: Dict) -> bool:
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        updates["updatedAt"] = datetime.utcnow()

        result = await collection.update_one(
            {"sessionId": session_id},
            {"$set": updates}
        )

        return result.modified_count > 0

    # ---------------------------
    # DELETE
    # ---------------------------
    @staticmethod
    async def delete_evaluation(session_id: str) -> bool:
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        result = await collection.delete_one({"sessionId": session_id})
        return result.deleted_count > 0

    # ---------------------------
    # STATISTICS
    # ---------------------------
    @staticmethod
    async def get_user_statistics(username: str) -> Dict:
        """
        Returns aggregate statistics for a user.
        """
        db = MongoDB.get_db()
        collection = db[EvaluationService.COLLECTION_NAME]

        pipeline = [
            {"$match": {"username": username}},
            {"$group": {
                "_id": None,
                "total_interviews": {"$sum": 1},
                "avg_overall_percent": {"$avg": "$overall_percent"},
                "max_score": {"$max": "$overall_percent"},
                "min_score": {"$min": "$overall_percent"}
            }}
        ]

        result = await collection.aggregate(pipeline).to_list(length=1)

        if result:
            stats = result[0]
            stats.pop("_id")
            return stats

        return {
            "total_interviews": 0,
            "avg_overall_percent": 0,
            "max_score": 0,
            "min_score": 0
        }
