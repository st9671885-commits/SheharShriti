"""
SHEHARSHRITI MongoDB connection.

Default connection (MongoDB Compass / local MongoDB):
    mongodb://localhost:27017
Database name:
    sheharshriti

To use another server (for example MongoDB Atlas) set an environment
variable BEFORE starting the backend:
    $env:MONGODB_URI = "mongodb+srv://user:password@cluster.mongodb.net"
"""
import os

from pymongo import ASCENDING, MongoClient, ReturnDocument

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("MONGODB_DB", "sheharshriti")

# MongoClient connects lazily, so importing this file never crashes.
# init_database() (called when the API starts) checks the connection.
client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client[DATABASE_NAME]

reports_col = db["reports"]
evidence_col = db["evidence"]
feedback_col = db["feedback"]
oversight_col = db["oversight_actions"]
counters_col = db["counters"]

# Hide MongoDB's internal "_id" field from API responses.
NO_ID = {"_id": 0}


def init_database():
    """Check the connection and create indexes. Raises if MongoDB is down."""
    client.admin.command("ping")

    reports_col.create_index([("incident_id", ASCENDING)], unique=True)
    reports_col.create_index([("department_code", ASCENDING)])
    reports_col.create_index([("field_team_code", ASCENDING)])
    evidence_col.create_index([("incident_id", ASCENDING)])
    evidence_col.create_index([("evidence_id", ASCENDING)], unique=True)
    feedback_col.create_index([("incident_id", ASCENDING)])
    feedback_col.create_index([("feedback_id", ASCENDING)], unique=True)
    oversight_col.create_index([("incident_id", ASCENDING)])


def database_is_online():
    try:
        client.admin.command("ping")
        return True
    except Exception:
        return False


def next_sequence(name):
    """Safe auto-increment counter (1, 2, 3 ...) kept in MongoDB."""
    counter = counters_col.find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return counter["seq"]


def insert_doc(collection, document):
    """
    Insert a COPY of the document. MongoDB adds an ObjectId "_id" to
    whatever it inserts, and that cannot be sent as JSON, so the
    original dictionary is kept clean.
    """
    collection.insert_one(dict(document))
    return document


def get_incident(incident_id):
    return reports_col.find_one({"incident_id": incident_id}, NO_ID)


def save_incident(incident):
    """Write a changed incident back to MongoDB."""
    reports_col.replace_one({"incident_id": incident["incident_id"]}, incident)


def get_all_incidents():
    return list(reports_col.find({}, NO_ID).sort("created_at", ASCENDING))
