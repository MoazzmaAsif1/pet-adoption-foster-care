import os
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME")

# Connect to MongoDB
client = MongoClient(MONGO_URI)
db = client[DB_NAME]

pets = db["pets"]

# Check existing records
existing_count = pets.count_documents({})

if existing_count >= 10000:
    print("Database already has 10,000 or more pets.")
else:
    remaining = 10000 - existing_count
    pet_types = ["Dog", "Cat", "Bird", "Other"]
    documents = []

    for i in range(remaining):
        number = existing_count + i + 1

        if number % 100 == 0:
            status = "Adopted"
        elif number % 100 == 1:
            status = "Fostered"
        else:
            status = "Available"

        pet = {
            "name": f"Pet {number}",
            "petType": pet_types[number % 4],
            "age": number % 15,
            "breed": f"Breed {number % 20}",
            "status": status
        }

        documents.append(pet)

    if documents:
        pets.insert_many(documents)

    print(f"{len(documents)} pets inserted successfully!")

print("Total pets in database:", pets.count_documents({}))

client.close()
