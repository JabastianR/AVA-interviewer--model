# models/interview_evaluation.py
from datetime import datetime
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field, field_serializer
from pydantic_core import core_schema
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic v2"""
    
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler):
        """Pydantic v2 validator"""
        return core_schema.union_schema([
            core_schema.is_instance_schema(ObjectId),
            core_schema.chain_schema([
                core_schema.str_schema(),
                core_schema.no_info_plain_validator_function(cls.validate),
            ])
        ])
    
    @classmethod
    def validate(cls, v):
        """Validate ObjectId"""
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str):
            if not ObjectId.is_valid(v):
                raise ValueError("Invalid ObjectId")
            return ObjectId(v)
        raise ValueError("Invalid ObjectId")
    
    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        """JSON schema for Pydantic v2"""
        return {"type": "string"}


class Answer(BaseModel):
    """Technical answer with type field"""
    question: str
    answer: str = ""
    type: str = Field(default="role", pattern="^(role|resume)$")
    score: int = Field(default=0, ge=0, le=100)
    marks: int = Field(default=0, ge=0, le=5)
    feedback: str = ""

    model_config = {
        "json_schema_extra": {
            "example": {
                "question": "What is polymorphism?",
                "answer": "Polymorphism allows objects...",
                "type": "role",
                "score": 85,
                "marks": 4,
                "feedback": "Good explanation with examples"
            }
        }
    }


class HRAnswer(BaseModel):
    """HR answer without type field"""
    question: str
    answer: str = ""
    score: int = Field(default=0, ge=0, le=100)
    marks: int = Field(default=0, ge=0, le=5)
    feedback: str = ""

    model_config = {
        "json_schema_extra": {
            "example": {
                "question": "Tell me about yourself",
                "answer": "I am a software engineer...",
                "score": 90,
                "marks": 5,
                "feedback": "Well-structured response"
            }
        }
    }


class TechnicalSection(BaseModel):
    """Technical evaluation section"""
    answers: List[Answer] = Field(default_factory=list)
    score: int = Field(default=0, ge=0)
    role_score: int = Field(default=0, ge=0)
    resume_score: int = Field(default=0, ge=0)
    role_percent: int = Field(default=0, ge=0, le=100)
    resume_percent: int = Field(default=0, ge=0, le=100)
    technical_percent: int = Field(default=0, ge=0, le=100)


class HRSection(BaseModel):
    """HR evaluation section"""
    answers: List[HRAnswer] = Field(default_factory=list)
    score: int = Field(default=0, ge=0)
    hr_percent: int = Field(default=0, ge=0, le=100)


class FeedbackSummary(BaseModel):
    """Consolidated feedback summary"""
    technical_feedback: List[str] = Field(default_factory=list)
    hr_feedback: List[str] = Field(default_factory=list)
    communication_feedback: List[str] = Field(default_factory=list)
    tips_to_improve: List[str] = Field(default_factory=list)


class InterviewEvaluation(BaseModel):
    """Main interview evaluation document"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    username: str
    session_id: str = Field(alias="sessionId")
    role: str
    
    technical: TechnicalSection
    hr: HRSection
    
    overall: int = Field(default=0, ge=0)
    overall_percent: int = Field(default=0, ge=0, le=100)
    
    feedback_summary: FeedbackSummary
    
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    # Pydantic v2 configuration
    model_config = {
        "populate_by_name": True,  # ✅ Changed from allow_population_by_field_name
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {  # ✅ Changed from schema_extra
            "example": {
                "username": "john_doe",
                "sessionId": "sess_123456",
                "role": "Full Stack Developer",
                "technical": {
                    "answers": [],
                    "score": 65,
                    "role_score": 30,
                    "resume_score": 35,
                    "role_percent": 85,
                    "resume_percent": 87,
                    "technical_percent": 86
                },
                "hr": {
                    "answers": [],
                    "score": 20,
                    "hr_percent": 80
                },
                "overall": 85,
                "overall_percent": 85,
                "feedback_summary": {
                    "technical_feedback": [],
                    "hr_feedback": [],
                    "communication_feedback": [],
                    "tips_to_improve": []
                }
            }
        }
    }
    
    # Serialize ObjectId to string for JSON
    @field_serializer('id')
    def serialize_id(self, value: PyObjectId, _info):
        return str(value)


# MongoDB collection indexes
INTERVIEW_EVALUATION_INDEXES = [
    [("username", 1), ("createdAt", -1)],
    [("sessionId", 1)],
    [("role", 1)],
    [("overall_percent", -1)],
    [("createdAt", -1)],
]