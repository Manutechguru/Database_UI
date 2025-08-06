from sqlalchemy import Column, Integer, String
from database import Base

# ================================
# User Table: Handles login/signup
# ================================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    phone_number = Column(String(20), nullable=True)
    role = Column(String(50), nullable=False, default="user")

# ==========================================
# Candidate Table: Stores candidate profiles
# ==========================================
class Candidate(Base):
    __tablename__ = "database_test"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    candidate_name = Column(String(100), nullable=False)
    contact = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    location = Column(String(100), nullable=True)
    skillset = Column(String(500), nullable=True)
    relevant_experience = Column(String(100), nullable=True)
    it_experience = Column(String(100), nullable=True)
    education = Column(String(255), nullable=True)
    company = Column(String(255), nullable=True)
    resumelinks = Column(String(1000), nullable=True)
    comment = Column(String(1000), nullable=True)
    clients = Column(String(255), nullable=True)
    notice_period = Column(String(250), nullable=True)
