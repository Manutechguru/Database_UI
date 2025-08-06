from pydantic import BaseModel, EmailStr
from typing import Optional

# ===================================
# USER SCHEMAS
# ===================================

class UserCreate(BaseModel):
    """
    Schema for creating a new user.
    """
    username: str
    email: EmailStr
    password: str
    phone_number: Optional[str] = None
    role: str = "user"  # Default role during signup

class UserLogin(BaseModel):
    """
    Schema for user login.
    """
    email: EmailStr
    password: str

class UserOut(BaseModel):
    """
    Schema for sending user data in responses.
    """
    id: int
    username: str
    email: EmailStr
    phone_number: Optional[str]
    role: str

    class Config:
        orm_mode = True

# ===================================
# CANDIDATE SCHEMAS
# ===================================

class CandidateOut(BaseModel):
    """
    Schema for sending candidate data in responses.
    """
    id: int
    candidate_name: Optional[str]
    contact: Optional[str]
    email: Optional[str]
    location: Optional[str]
    skillset: Optional[str]
    relevant_experience: Optional[str]
    it_experience: Optional[str]
    education: Optional[str]
    company: Optional[str]
    resumelinks: Optional[str]
    comment: Optional[str]
    clients: Optional[str]  # Renamed to match updated models.py
    notice_period: Optional[str]

    class Config:
        orm_mode = True
