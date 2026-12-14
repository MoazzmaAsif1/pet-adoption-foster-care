from pymongo import MongoClient, ReturnDocument
from dotenv import load_dotenv
from datetime import datetime, timezone
import os

# ==========================================
# 1. DATABASE CONNECTION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

client = MongoClient(
    os.getenv("MONGO_URI"),
    serverSelectionTimeoutMS=5000
)

db = client[os.getenv("DB_NAME", "pet_adoption_db")]

client.admin.command("ping")
print("MongoDB Connected Successfully!")


# ==========================================
# 2. COLLECTION VALIDATION
# ==========================================

user_validator = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["name", "email", "password", "created_at"],
        "properties": {
            "name": {"bsonType": "string", "minLength": 2},
            "email": {
                "bsonType": "string",
                "pattern": "^.+@.+\\..+$"
            },
            "password": {"bsonType": "string", "minLength": 6},
            "created_at": {"bsonType": "date"},
            "role": {
                "bsonType": "string",
                "enum": ["user", "admin"]
            }
        }
    }
}

if "users" not in db.list_collection_names():
    db.create_collection("users", validator=user_validator)
else:
    db.command({
        "collMod": "users",
        "validator": user_validator,
        "validationLevel": "strict",
        "validationAction": "error"
    })

print("Users validation applied!")


pet_validator = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["name", "petType", "age", "breed", "status"],
        "properties": {
            "name": {"bsonType": "string", "minLength": 2},
            "petType": {
                "bsonType": "string",
                "enum": ["Dog", "Cat", "Bird", "Other"]
            },
            "age": {
                "bsonType": ["int", "long"],
                "minimum": 0
            },
            "breed": {"bsonType": "string"},
            "status": {
                "bsonType": "string",
                "enum": ["Available", "Adopted", "Fostered"]
            }
        }
    }
}

if "pets" not in db.list_collection_names():
    db.create_collection("pets", validator=pet_validator)
else:
    db.command({
        "collMod": "pets",
        "validator": pet_validator,
        "validationLevel": "strict",
        "validationAction": "error"
    })

print("Pets validation applied!")


# ==========================================
# 3. TEST INVALID DATA
# ==========================================

try:
    db.pets.insert_one({
        "name": "Invalid Pet",
        "petType": "Tiger",
        "age": -5,
        "breed": "Unknown",
        "status": "Available"
    })
    print("Warning: Invalid data was accepted!")
except Exception:
    print("Invalid data rejected successfully!")


# ==========================================
# 4. INDEXES
# ==========================================

db.users.create_index(
    [("email", 1)],
    unique=True,
    name="unique_user_email"
)

db.pets.create_index(
    [("status", 1)],
    name="pet_status_index"
)

db.pets.create_index(
    [("petType", 1), ("status", 1)],
    name="pet_type_status_index"
)

print("Unique, single-field and compound indexes created!")


# ==========================================
# 5. QUERY OPTIMIZATION
# ==========================================

# Remove only the single-field status index.
# Compound index remains unchanged.
db.pets.drop_index("pet_status_index")

before_result = db.command({
    "explain": {
        "find": "pets",
        "filter": {"status": "Adopted"}
    },
    "verbosity": "executionStats"
})

db.pets.create_index(
    [("status", 1)],
    name="pet_status_index"
)

after_result = db.command({
    "explain": {
        "find": "pets",
        "filter": {"status": "Adopted"}
    },
    "verbosity": "executionStats"
})

before = before_result["executionStats"]
after = after_result["executionStats"]

print("\n--- BEFORE INDEX ---")
print("Documents Examined:", before["totalDocsExamined"])
print("Execution Time:", before["executionTimeMillis"], "ms")

print("\n--- AFTER INDEX ---")
print("Documents Examined:", after["totalDocsExamined"])
print("Execution Time:", after["executionTimeMillis"], "ms")

print("\nQuery Optimization Test Completed!")


# ==========================================
# 6. AGGREGATION
# ==========================================

pipeline = [
    {"$match": {"status": {"$in": ["Available", "Adopted", "Fostered"]}}},
    {
        "$group": {
            "_id": "$status",
            "totalPets": {"$sum": 1}
        }
    },
    {"$sort": {"totalPets": -1}}
]

aggregation_result = list(db.pets.aggregate(pipeline))

print("\n--- PET STATUS REPORT ---")
for item in aggregation_result:
    print(item["_id"], ":", item["totalPets"])


# ==========================================
# 7. CONCURRENCY CONTROL
# ==========================================

concurrency = db["concurrency_demo"]

concurrency.update_one(
    {"_id": "last_pet"},
    {"$set": {"remaining": 1}},
    upsert=True
)

result = concurrency.find_one_and_update(
    {
        "_id": "last_pet",
        "remaining": {"$gt": 0}
    },
    {"$inc": {"remaining": -1}},
    return_document=ReturnDocument.AFTER
)

if result:
    print("\nPet successfully reserved using atomic update!")
else:
    print("\nNo pets available for reservation!")

# Reset demonstration record for the next test
concurrency.update_one(
    {"_id": "last_pet"},
    {"$set": {"remaining": 1}}
)


# ==========================================
# 8. PAGINATION AND PROJECTION
# ==========================================

page_number = 1
page_size = 10

pets_page = list(
    db.pets.find(
        {"status": "Available"},
        {"name": 1, "petType": 1, "age": 1, "breed": 1, "_id": 0}
    )
    .skip((page_number - 1) * page_size)
    .limit(page_size)
)

print("\n--- PAGINATED PET RESULTS ---")
print("Pets returned:", len(pets_page))

for pet in pets_page:
    print(pet)


# ==========================================
# 9. TRANSACTION DEMONSTRATION
# ==========================================

def transaction_demo(session):
    db.transaction_demo.insert_one(
        {"item": "Demo Pet", "action": "Created"},
        session=session
    )

    db.transaction_logs.insert_one(
        {"message": "Demo transaction log"},
        session=session
    )

    # Deliberately raise an error to test rollback
    raise RuntimeError("Intentional error for rollback test")


try:
    with client.start_session() as session:
        session.with_transaction(transaction_demo)

except RuntimeError as error:
    print("\nTransaction rollback tested:", error)

except Exception as error:
    print("\nTransaction could not run.")
    print("MongoDB may need replica-set configuration.")
    print("Details:", error)


# ==========================================
# 10. LARGE DATA CHECK
# ==========================================

total_pets = db.pets.count_documents({})

print("\nTotal pets in database:", total_pets)

if total_pets >= 10000:
    print("Large Data requirement: 10,000 records verified!")
else:
    print("More sample data is required!")


# ==========================================
# FINISH
# ==========================================

print("\nDatabase setup script completed!")

client.close()
