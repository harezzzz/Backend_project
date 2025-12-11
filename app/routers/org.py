from fastapi import APIRouter, HTTPException, Depends, status
from app.db.database import db
from app.models.data_models import (
    OrganizationCreate, OrganizationResponse, OrganizationUpdate, 
    OrganizationInDB, AdminUser, TokenData
)
from app.utils.auth import get_password_hash, create_access_token
from app.routers.auth import get_current_admin
from app.core.config import settings

router = APIRouter()

@router.post("/create", response_model=OrganizationResponse)
async def create_organization(org_data: OrganizationCreate):
    master_db = db.get_master_db()
    
    # 1. Validate organization name
    existing_org = await master_db["organizations"].find_one({"organization_name": org_data.organization_name})
    if existing_org:
        raise HTTPException(status_code=400, detail="Organization name already exists")
        
    existing_admin = await master_db["admins"].find_one({"email": org_data.email})
    if existing_admin:
        raise HTTPException(status_code=400, detail="Admin email already exists")

    # 2. Derive collection name
    collection_name = f"org_{org_data.organization_name}"
    
    # 3. Create Admin User
    hashed_pwd = get_password_hash(org_data.password)
    admin_user = AdminUser(
        email=org_data.email,
        hashed_password=hashed_pwd,
        organization_name=org_data.organization_name
    )
    
    # 4. Store in Master DB (Admin & Org)
    await master_db["admins"].insert_one(admin_user.dict())
    
    new_org = OrganizationInDB(
        organization_name=org_data.organization_name,
        email=org_data.email,
        collection_name=collection_name,
        admin_id=org_data.email # Using email as link for simplicity
    )
    await master_db["organizations"].insert_one(new_org.dict())
    
    # 5. Programmatically create collection (Optional: insert a dummy doc or index to ensure it exists)
    # MongoDB creates collections lazily, so just accessing it `db[collection_name]` is enough usually when we write.
    # To strictly "create" it, we can create an index or insert metadata.
    org_db_collection = db.get_org_db(collection_name)
    await org_db_collection.insert_one({"type": "metadata", "created_at": "now", "info": "Organization Initialized"})

    return OrganizationResponse(
        organization_name=new_org.organization_name,
        email=new_org.email,
        collection_name=new_org.collection_name
    )

@router.get("/get", response_model=OrganizationResponse)
async def get_organization(organization_name: str):
    master_db = db.get_master_db()
    org = await master_db["organizations"].find_one({"organization_name": organization_name})
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return OrganizationResponse(**org)

@router.put("/update", response_model=OrganizationResponse)
async def update_organization(
    org_data: OrganizationUpdate,
    current_admin: TokenData = Depends(get_current_admin)
):
    # Requirement: "Dynamically handle the new collection creation... and sync"
    # Note: Logic usually restricts this to the Admin of the org, but the Requirements Input includes `organization_name`, `email`, `password`.
    # It seems this is an "Update Org Details" endpoint. 
    # If the user is logged in as Admin of Org A, can they update Org A's name? Yes.
    
    if current_admin.organization_name != org_data.organization_name and org_data.organization_name:
         # If changing name, ensure user is authorized for the OLD name (which is current_admin.org_name)
         pass 

    master_db = db.get_master_db()
    
    # Fetch current org
    # We find the org that the ADMIN belongs to, or the one specified? 
    # The requirement considers `organization_name` as INPUT.
    # Assuming the input `organization_name` is the TARGET to update (if we were super admin) 
    # OR the NEW name.
    # Given typical update flows: 
    # If I am admin of "OrgA", I want to update "OrgA" to "OrgB".
    # So I pass `organization_name="OrgB"`.
    # But how do we know which org to update? Based on the Token?
    # Yes, `current_admin.organization_name`.
    
    current_org_doc = await master_db["organizations"].find_one({"organization_name": current_admin.organization_name})
    if not current_org_doc:
         raise HTTPException(status_code=404, detail="Organization not found")
         
    updates = {}
    new_org_name = org_data.organization_name
    old_collection_name = current_org_doc["collection_name"]
    
    # Handle Name Change & Migration
    if new_org_name and new_org_name != current_admin.organization_name:
        # Check uniqueness
        if await master_db["organizations"].find_one({"organization_name": new_org_name}):
             raise HTTPException(status_code=400, detail="New organization name already exists")
             
        new_collection_name = f"org_{new_org_name}"
        
        # Sync Data: Copy Old Collection -> New Collection
        old_coll = db.get_org_db(old_collection_name)
        new_coll = db.get_org_db(new_collection_name)
        
        # Async copy
        async for doc in old_coll.find({}):
            await new_coll.insert_one(doc)
            
        # Optional: Drop old ? I'll keep it for safety but typically you'd archive/drop.
        # await old_coll.drop()
        
        updates["organization_name"] = new_org_name
        updates["collection_name"] = new_collection_name
        
        # Also update Admin user's organization_name reference
        await master_db["admins"].update_one(
            {"email": current_admin.email}, 
            {"$set": {"organization_name": new_org_name}}
        )

    if org_data.email:
        updates["email"] = org_data.email
        # Update admin email too? 
        # Requirement says "email (admin email)" is input.
        await master_db["admins"].update_one(
            {"email": current_org_doc["email"]}, # Search by old email
            {"$set": {"email": org_data.email}}
        )
        updates["admin_id"] = org_data.email

    # Update Password if provided
    if org_data.password:
         new_hash = get_password_hash(org_data.password)
         # We need to update the admin credentials
         admin_email_query = updates.get("email", current_org_doc["email"])
         await master_db["admins"].update_one(
            {"email": admin_email_query}, 
            {"$set": {"hashed_password": new_hash}}
        )

    if updates:
        await master_db["organizations"].update_one(
            {"organization_name": current_org_doc["organization_name"]},
            {"$set": updates}
        )
        
    # Return updated
    updated_doc = await master_db["organizations"].find_one({"organization_name": new_org_name or current_org_doc["organization_name"]})
    return OrganizationResponse(**updated_doc)

@router.delete("/delete")
async def delete_organization(
    organization_name: str, 
    current_admin: TokenData = Depends(get_current_admin)
):
    # Requirement: "Allow deletion for respective authenticated user only"
    if current_admin.organization_name != organization_name:
        raise HTTPException(status_code=403, detail="Not authorized to delete this organization")
        
    master_db = db.get_master_db()
    org = await master_db["organizations"].find_one({"organization_name": organization_name})
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
        
    # Delete Collection
    coll_name = org["collection_name"]
    await db.get_org_db(coll_name).drop()
    
    # Delete Metadata
    await master_db["organizations"].delete_one({"organization_name": organization_name})
    await master_db["admins"].delete_one({"organization_name": organization_name})
    
    return {"detail": f"Organization {organization_name} and its data deleted successfully"}

