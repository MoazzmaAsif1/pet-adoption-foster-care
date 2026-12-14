from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
import os

# ---------------- CONFIGURATION ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
CORS(app)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

client = MongoClient(
    os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/"),
    serverSelectionTimeoutMS=5000
)
db = client[os.getenv("DB_NAME", "pet_adoption_db")]

users = db["users"]
pets = db["pets"]
adoption_requests = db["adoption_requests"]
foster_requests = db["foster_requests"]


def serialize(data):
    if isinstance(data, list):
        return [serialize(item) for item in data]
    if isinstance(data, dict):
        return {
            key: serialize(value)
            for key, value in data.items()
        }
    if isinstance(data, ObjectId):
        return str(data)
    if isinstance(data, datetime):
        return data.isoformat()
    return data


# ---------------- AUTHENTICATION ----------------

def token_required(role=None):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization", "")

            if token.startswith("Bearer "):
                token = token[7:]

            if not token:
                return jsonify({"error": "Login required"}), 401

            try:
                data = jwt.decode(
                    token,
                    app.config["SECRET_KEY"],
                    algorithms=["HS256"]
                )
                current_user = users.find_one(
                    {"_id": ObjectId(data["user_id"])}
                )

                if not current_user:
                    return jsonify({"error": "User not found"}), 401

                if role and current_user.get("role", "user") != role:
                    return jsonify({"error": "Access denied"}), 403

            except Exception:
                return jsonify({"error": "Invalid or expired token"}), 401

            return function(current_user, *args, **kwargs)

        return wrapper
    return decorator


# ---------------- HOME & HEALTH ----------------

@app.route("/")
def home():
    return jsonify({
        "message": "Pet Adoption & Foster Care System",
        "status": "Backend is working"
    })


@app.route("/api/health")
def health():
    try:
        client.admin.command("ping")
        return jsonify({
            "status": "success",
            "message": "MongoDB Connected Successfully!"
        })
    except Exception:
        return jsonify({"status": "error"}), 500


# ---------------- SIGNUP ----------------

@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json() or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    if users.find_one({"email": email}):
        return jsonify({"error": "Email already registered"}), 409

    user = {
        "name": name,
        "email": email,
        "password": generate_password_hash(password),
        "role": "user",
        "created_at": datetime.now(timezone.utc)
    }

    result = users.insert_one(user)

    return jsonify({
        "message": "Signup successful",
        "user_id": str(result.inserted_id)
    }), 201


# ---------------- LOGIN ----------------

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = users.find_one({"email": email})

    if not user or not check_password_hash(user["password"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    token = jwt.encode({
        "user_id": str(user["_id"]),
        "exp": datetime.now(timezone.utc) + timedelta(hours=24)
    }, app.config["SECRET_KEY"], algorithm="HS256")

    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "email": user["email"],
            "role": user.get("role", "user")
        }
    })


# ---------------- PET LIST + PAGINATION ----------------

@app.route("/api/pets", methods=["GET"])
def get_pets():
    page = max(request.args.get("page", 1, type=int), 1)
    limit = min(max(request.args.get("limit", 10, type=int), 1), 100)
    skip = (page - 1) * limit

    query = {}
    status = request.args.get("status")
    pet_type = request.args.get("petType")

    if status:
        query["status"] = status
    if pet_type:
        query["petType"] = pet_type

    results = list(
        pets.find(
            query,
            {
                "name": 1,
                "petType": 1,
                "age": 1,
                "breed": 1,
                "status": 1
            }
        ).skip(skip).limit(limit)
    )

    return jsonify({
        "page": page,
        "limit": limit,
        "total": pets.count_documents(query),
        "pets": serialize(results)
    })


# ---------------- ADD PET (ADMIN) ----------------

@app.route("/api/pets", methods=["POST"])
@token_required(role="admin")
def add_pet(current_user):
    data = request.get_json() or {}

    required = ["name", "petType", "age", "breed"]
    if not all(field in data for field in required):
        return jsonify({"error": "All pet fields are required"}), 400

    try:
        pet = {
            "name": data["name"],
            "petType": data["petType"],
            "age": int(data["age"]),
            "breed": data["breed"],
            "status": "Available"
        }
        result = pets.insert_one(pet)
        return jsonify({
            "message": "Pet added",
            "pet_id": str(result.inserted_id)
        }), 201
    except Exception as error:
        return jsonify({"error": str(error)}), 400


# ---------------- UPDATE PET (ADMIN) ----------------

@app.route("/api/pets/<pet_id>", methods=["PUT"])
@token_required(role="admin")
def update_pet(current_user, pet_id):
    data = request.get_json() or {}
    allowed = ["name", "petType", "age", "breed", "status"]
    updates = {key: data[key] for key in allowed if key in data}

    if "age" in updates:
        updates["age"] = int(updates["age"])

    if not updates:
        return jsonify({"error": "No update fields provided"}), 400

    try:
        result = pets.update_one(
            {"_id": ObjectId(pet_id)},
            {"$set": updates}
        )
        if result.matched_count == 0:
            return jsonify({"error": "Pet not found"}), 404

        return jsonify({"message": "Pet updated"})
    except Exception as error:
        return jsonify({"error": str(error)}), 400


# ---------------- DELETE PET (ADMIN) ----------------

@app.route("/api/pets/<pet_id>", methods=["DELETE"])
@token_required(role="admin")
def delete_pet(current_user, pet_id):
    try:
        result = pets.delete_one({"_id": ObjectId(pet_id)})
        if result.deleted_count == 0:
            return jsonify({"error": "Pet not found"}), 404
        return jsonify({"message": "Pet deleted"})
    except Exception:
        return jsonify({"error": "Invalid pet ID"}), 400


# ---------------- ATOMIC ADOPTION / CONCURRENCY ----------------

@app.route("/api/pets/<pet_id>/adopt", methods=["POST"])
@token_required()
def adopt_pet(current_user, pet_id):
    try:
        result = pets.find_one_and_update(
            {
                "_id": ObjectId(pet_id),
                "status": "Available"
            },
            {"$set": {"status": "Adopted"}},
            return_document=ReturnDocument.AFTER
        )

        if not result:
            return jsonify({
                "message": "Pet is no longer available"
            }), 409

        adoption_requests.insert_one({
            "user_id": current_user["_id"],
            "pet_id": result["_id"],
            "created_at": datetime.now(timezone.utc)
        })

        return jsonify({
            "message": "Adoption successful",
            "pet": serialize(result)
        })
    except Exception as error:
        return jsonify({"error": str(error)}), 400


# ---------------- FOSTER REQUEST ----------------

@app.route("/api/pets/<pet_id>/foster", methods=["POST"])
@token_required()
def foster_pet(current_user, pet_id):
    try:
        pet = pets.find_one({
            "_id": ObjectId(pet_id),
            "status": "Available"
        })

        if not pet:
            return jsonify({"error": "Pet not available"}), 404

        result = foster_requests.insert_one({
            "user_id": current_user["_id"],
            "pet_id": pet["_id"],
            "status": "Pending",
            "created_at": datetime.now(timezone.utc)
        })

        return jsonify({
            "message": "Foster request submitted",
            "request_id": str(result.inserted_id)
        }), 201
    except Exception as error:
        return jsonify({"error": str(error)}), 400


# ---------------- AGGREGATION DASHBOARD ----------------

@app.route("/api/admin/dashboard", methods=["GET"])
@token_required(role="admin")
def dashboard(current_user):
    pipeline = [
        {
            "$match": {
                "status": {
                    "$in": ["Available", "Adopted", "Fostered"]
                }
            }
        },
        {
            "$group": {
                "_id": "$status",
                "totalPets": {"$sum": 1}
            }
        },
        {"$sort": {"totalPets": -1}}
    ]

    result = list(pets.aggregate(pipeline))

    return jsonify({
        "totalPets": pets.count_documents({}),
        "statusReport": serialize(result)
    })


# ---------------- TRANSACTION + ROLLBACK TEST ----------------

@app.route("/api/admin/transaction-test", methods=["POST"])
@token_required(role="admin")
def transaction_test(current_user):

    def transaction_work(session):
        db.transaction_demo.insert_one(
            {"item": "Demo Pet", "created_at": datetime.now(timezone.utc)},
            session=session
        )
        db.transaction_logs.insert_one(
            {"message": "Transaction test"},
            session=session
        )
        raise RuntimeError("Intentional failure to test rollback")

    try:
        with client.start_session() as session:
            session.with_transaction(transaction_work)

        return jsonify({"message": "Transaction completed"})

    except RuntimeError:
        return jsonify({
            "message": "Rollback successful: transaction changes were cancelled",
            "rollback_test": True
        })

    except PyMongoError as error:
        return jsonify({
            "message": "Transaction unavailable. MongoDB needs replica set or Atlas.",
            "details": str(error)
        }), 503


# ---------------- RUN SERVER ----------------

if __name__ == "__main__":
    print("Pet Adoption Backend Starting...")
    app.run(debug=True, port=5000)
