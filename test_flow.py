import httpx
import time

BASE_URL = "http://localhost:8000"
ORG_NAME = "TestCompany"
ADMIN_EMAIL = "admin@testcompany.com"
PASSWORD = "securepassword123"

def test_flow():
    with httpx.Client(base_url=BASE_URL) as client:
        print("1. Creating Organization...")
        response = client.post("/org/create", json={
            "organization_name": ORG_NAME,
            "email": ADMIN_EMAIL,
            "password": PASSWORD
        })
        if response.status_code == 200:
            print("   Success:", response.json())
        else:
            print("   Failed:", response.text)
            # If it failed because it exists, that's fine for re-runs, but let's try to login
            
        print("\n2. Logging in as Admin...")
        response = client.post("/admin/login", json={
            "email": ADMIN_EMAIL,
            "password": PASSWORD
        })
        if response.status_code != 200:
            print("   Login Failed:", response.text)
            return
            
        token = response.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}
        print("   Login Success. Token received.")
        
        print("\n3. Get Organization...")
        response = client.get(f"/org/get?organization_name={ORG_NAME}", headers=headers)
        print("   Get Org Result:", response.json())
        
        print("\n4. Update Organization (Update Email)...")
        NEW_EMAIL = "newadmin@testcompany.com"
        response = client.put("/org/update", json={
            "organization_name": ORG_NAME,
            "email": NEW_EMAIL
        }, headers=headers)
        print("   Update Result:", response.json())
        
        # Note: If email changed, the next login needs new email.
        # But we reused the token which is valid until expiry.
        
        print("\n5. Delete Organization...")
        response = client.delete(f"/org/delete?organization_name={ORG_NAME}", headers=headers)
        print("   Delete Result:", response.json())

if __name__ == "__main__":
    # Wait for server to start if running via automation, but here we assume server is running.
    try:
        test_flow()
    except Exception as e:
        print("Error during test:", e)
