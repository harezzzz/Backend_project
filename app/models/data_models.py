from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

# --- Master DB Models ---

class OrganizationBase(BaseModel):
    organization_name: str
    email: EmailStr

class OrganizationCreate(OrganizationBase):
    password: str

class OrganizationUpdate(BaseModel):
    organization_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class OrganizationInDB(OrganizationBase):
    collection_name: str
    admin_id: str  # Reference to the AdminUser
    
class OrganizationResponse(OrganizationBase):
    collection_name: str

class AdminUser(BaseModel):
    email: EmailStr
    hashed_password: str
    organization_name: str
    
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email:  Optional[str] = None
    organization_name: Optional[str] = None
