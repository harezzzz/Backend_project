from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from app.core.config import settings
from app.db.database import db
from app.models.data_models import Token, TokenData
from app.utils.auth import verify_password, create_access_token
from typing import Annotated
from datetime import timedelta

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="admin/login")

async def get_current_admin(token: Annotated[str, Depends(oauth2_scheme)]):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        org_name: str = payload.get("org")
        if email is None or org_name is None:
            raise credentials_exception
        token_data = TokenData(email=email, organization_name=org_name)
    except JWTError:
        raise credentials_exception
        
    master_db = db.get_master_db()
    user = await master_db["admins"].find_one({"email": email, "organization_name": org_name})
    if user is None:
        raise credentials_exception
    return token_data

@router.post("/admin/login", response_model=Token)
async def login_for_access_token(form_data: Annotated[dict, Depends(lambda: {})]): 
    # NOTE: User asked for JSON input body for login: {email, password}
    # standard OAuth2PasswordRequestForm expects form-data.
    # The prompt says: "Endpoint: POST /admin/login ... Input: email, password". 
    # I will support JSON body as requested, not form-data, but for swagger UI testing `OAuth2PasswordBearer` expects a specific flow.
    # To strictly follow requirements (JSON body), I will use a Pydantic model for the body.
    # However, `get_current_admin` uses `OAuth2PasswordBearer`, which looks for the header.
    # I will adapt the login endpoint to accept the JSON body and return the token.
    pass

# Redefining the router to use proper body model
from pydantic import BaseModel

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
async def login(login_request: LoginRequest):
    master_db = db.get_master_db()
    # Check if user exists
    user = await master_db["admins"].find_one({"email": login_request.email})
    if not user or not verify_password(login_request.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    # Include org info in token
    access_token = create_access_token(
        data={"sub": user["email"], "org": user["organization_name"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

