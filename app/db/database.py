from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

class Database:
    client: AsyncIOMotorClient = None

    def connect(self):
        self.client = AsyncIOMotorClient(settings.MONGO_URL)
        print("Connected to MongoDB")

    def close(self):
        if self.client:
            self.client.close()
            print("Disconnected from MongoDB")

    def get_master_db(self):
        return self.client[settings.MASTER_DB_NAME]

    def get_org_db(self, org_collection_name: str):
        # In this task, "collection" per org was requested, but usually multi-tenant means DB per org or collection per org.
        # The requirement says: "Dynamically create a new Mongo collection specifically for the organization. Example collection name pattern: org_<organization_name>."
        # However, it also says "sync the existing data to the new Table/Collection".
        # And later "Handle deletion of the relevant collections of this organization".
        # This implies all org data sits in ONE collection? That seems odd for a full backend.
        # Re-reading: "The system should maintain a Master Database for global metadata and create dynamic collections for each organization."
        # This likely means each organization has its OWN collection(s) or a main collection.
        # Given "create a new Mongo collection... org_<org_name>", it implies the Org's data lives in `master_db['org_name']` OR a separate DB.
        # I will assume we use the Master DB and create a collection `org_{name}` for that org's data.
        return self.client[settings.MASTER_DB_NAME][org_collection_name]

db = Database()
