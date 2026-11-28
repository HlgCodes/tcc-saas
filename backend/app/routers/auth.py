from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from .. import models
from ..auth import verify_password, create_token, get_current_admin
from ..database import get_db

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login", tags=["Auth"])
def login(data: LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(models.AdminUser).filter(models.AdminUser.email == data.email).first()
    if not admin or not admin.is_active or not verify_password(data.password, admin.password_hash):
        raise HTTPException(401, "Credenciales invalidas")
    return {"access_token": create_token(admin), "token_type": "bearer", "email": admin.email}


@router.get("/me", tags=["Auth"])
def me(admin: models.AdminUser = Depends(get_current_admin)):
    return {"id": admin.id, "email": admin.email, "name": admin.name, "role": "admin"}
