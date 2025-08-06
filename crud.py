from sqlalchemy.orm import Session
import models
import bcrypt
import re

# ==========================
# USER MANAGEMENT FUNCTIONS
# ==========================

def create_user(
    db: Session,
    username: str,
    email: str,
    password: str,
    phone_number: str,
    role: str = "user"  # Default role is 'user'
):
    """
    Create and save a new user with hashed password and role.
    """
    hashed_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode('utf-8')
    new_user = models.User(
        username=username,
        email=email,
        password=hashed_password,
        phone_number=phone_number,
        role=role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

def get_user_by_email(db: Session, email: str):
    """
    Fetch a user by email.
    """
    return db.query(models.User).filter(models.User.email == email).first()

def authenticate_user(db: Session, email: str, password: str):
    """
    Validate user credentials and return user if correct.
    Role can be accessed via user.role after this.
    """
    user = get_user_by_email(db, email)
    if user and bcrypt.checkpw(password.encode(), user.password.encode()):
        return user  # Frontend will read user.role and redirect
    return None

# ==========================
# CANDIDATE SEARCH FUNCTIONS
# ==========================

def extract_years_from_string(exp_str: str):
    """
    Extract number of years from a string like '5 years 2 months'.
    Returns 0 if format not found or invalid.
    """
    if exp_str:
        match = re.search(r"(\d+)\s*year", exp_str.lower())
        if match:
            return int(match.group(1))
    return 0

def search_candidates(db: Session, skill: str, location: str = "", experience_years: int = None):
    """
    Search for candidates by:
    - skill: mandatory
    - location: optional
    - experience_years: optional (checks IT experience only)
    """
    query = db.query(models.Candidate)
    query = query.filter(models.Candidate.skillset.ilike(f"%{skill}%"))

    if location:
        query = query.filter(models.Candidate.location.ilike(f"%{location}%"))

    candidates = query.all()

    if experience_years is not None:
        candidates = [
            c for c in candidates
            if extract_years_from_string(c.it_experience) >= experience_years
        ]

    return candidates

def search_candidates_with_all_skills(
    db: Session,
    skills_list: list,
    location: str = "",
    min_exp: int = None,
    max_exp: int = None
):
    """
    Search for candidates who match ALL skills,
    optional location,
    and optional experience range (based on it_experience string field).
    """
    query = db.query(models.Candidate)

    # Location filter
    if location:
        query = query.filter(models.Candidate.location.ilike(f"%{location}%"))

    candidates = query.all()
    filtered_candidates = []

    for candidate in candidates:
        if not candidate.skillset:
            continue

        candidate_skills = candidate.skillset.lower().split(',')
        candidate_skills = [s.strip() for s in candidate_skills]

        # Check if candidate has all required skills
        if all(skill.lower() in candidate_skills for skill in skills_list):
            candidate_exp = extract_years_from_string(candidate.it_experience)

            # Apply experience range filtering
            if min_exp is not None and max_exp is not None:
                if min_exp <= candidate_exp <= max_exp:
                    filtered_candidates.append(candidate)
            elif min_exp is not None:
                if candidate_exp >= min_exp:
                    filtered_candidates.append(candidate)
            else:
                filtered_candidates.append(candidate)

    return filtered_candidates
