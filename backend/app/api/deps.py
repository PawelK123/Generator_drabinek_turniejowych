from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User

# TYMCZASOWO: dopóki nie ma logowania, każdy request działa jako ten jeden użytkownik.
# Przy dodawaniu logowania podmieniamy tylko tę funkcję, reszta API zostaje bez zmian.
TEST_USER_EMAIL = "test@local"


def get_current_user(db: Session = Depends(get_db)) -> User:
    user = db.scalar(select(User).where(User.email == TEST_USER_EMAIL))
    if user is None:
        user = User(email=TEST_USER_EMAIL, password_hash="!")  # "!" = konto bez hasła
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
