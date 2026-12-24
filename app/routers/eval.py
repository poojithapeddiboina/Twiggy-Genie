import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import ProfileIn
from app.security import hash_password, create_access_token

router = APIRouter(prefix="/api/eval", tags=["evaluation"])

@router.post("/token")
def create_eval_token(profile: ProfileIn, db: Session = Depends(get_db)):
    # The challenge contract requires a fresh isolated user for every call.
    unique_email = f"eval-{uuid.uuid4()}@twiggy.test"
    user = User(email=unique_email, password_hash=hash_password(uuid.uuid4().hex),
                city=profile.city, diet=profile.diet, allergens=profile.allergens,
                default_budget=profile.budget)
    db.add(user); db.commit(); db.refresh(user)
    return {"token": create_access_token(user.id)}
