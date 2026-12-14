from pymongo import MongoClient
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone
from getpass import getpass
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

client = MongoClient(os.getenv("MONGO_URI"))
db = client[os.getenv("DB_NAME", "pet_adoption_db")]
users = db["users"]

name = input("Admin name: ").strip()
email = input("Admin email: ").strip().lower()
password = getpass("Admin password (minimum 6 characters): ")

if not name or not email or len(password) < 6:
    print("Please enter valid details. Password must be at least 6 characters.")
else:
    existing = users.find_one({"email": email})

    if existing:
        users.update_one(
            {"_id": existing["_id"]},
            {"$set": {"role": "admin"}}
        )
        print("Existing account promoted to ADMIN.")
    else:
        users.insert_one({
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "role": "admin",
            "created_at": datetime.now(timezone.utc)
        })
        print("Admin account created successfully!")

client.close()
