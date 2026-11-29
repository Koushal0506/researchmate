import os
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError


class DatabaseError(Exception):
    """Raised when MongoDB is not configured or a database operation fails."""


_cached_client: MongoClient | None = None
_cached_uri: str = ""


def _serialize_report(doc: dict) -> dict:
    """Convert a MongoDB report document into a JSON-serializable dict."""
    created_at = doc.get("created_at")
    if isinstance(created_at, datetime):
        created_str = created_at.astimezone(timezone.utc).isoformat()
    else:
        created_str = str(created_at or "")

    return {
        "id": str(doc["_id"]),
        "topic": doc.get("topic", ""),
        "depth": doc.get("depth", "standard"),
        "report": doc.get("report", ""),
        "sources": doc.get("sources", []),
        "created_at": created_str,
    }


def get_reports_collection():
    """Connect to MongoDB Atlas (reusing client pool) and return the reports collection."""
    global _cached_client, _cached_uri
    uri = os.getenv("MONGO_URI", "").strip()
    if not uri:
        raise DatabaseError("MONGO_URI is not configured in .env.")

    db_name = os.getenv("MONGO_DB_NAME", "researchmate").strip() or "researchmate"

    try:
        if _cached_client is None or _cached_uri != uri:
            _cached_client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            _cached_uri = uri
        db = _cached_client[db_name]
        return db["reports"]
    except PyMongoError as exc:
        raise DatabaseError(f"Failed to connect to MongoDB: {exc}") from exc


def save_research_report(topic: str, depth: str, report: str, sources: list[dict]) -> dict:
    """Save a completed research report to MongoDB and return the saved record."""
    collection = get_reports_collection()
    doc = {
        "topic": topic,
        "depth": depth,
        "report": report,
        "sources": sources or [],
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return _serialize_report(doc)
    except PyMongoError as exc:
        raise DatabaseError(f"Could not save research report: {exc}") from exc


def get_all_reports(limit: int = 50) -> list[dict]:
    """Fetch previously saved research reports sorted newest first."""
    collection = get_reports_collection()
    try:
        cursor = collection.find().sort("created_at", DESCENDING).limit(limit)
        return [_serialize_report(doc) for doc in cursor]
    except PyMongoError as exc:
        raise DatabaseError(f"Could not retrieve research history: {exc}") from exc


def get_report_by_id(report_id: str) -> dict | None:
    """Fetch a single saved research report by its MongoDB ObjectId."""
    try:
        oid = ObjectId(report_id)
    except InvalidId:
        return None

    collection = get_reports_collection()
    try:
        doc = collection.find_one({"_id": oid})
        return _serialize_report(doc) if doc else None
    except PyMongoError as exc:
        raise DatabaseError(f"Could not retrieve report: {exc}") from exc


def delete_report_by_id(report_id: str) -> bool:
    """Delete a saved research report by its MongoDB ObjectId."""
    try:
        oid = ObjectId(report_id)
    except InvalidId:
        return False

    collection = get_reports_collection()
    try:
        result = collection.delete_one({"_id": oid})
        return result.deleted_count > 0
    except PyMongoError as exc:
        raise DatabaseError(f"Could not delete report: {exc}") from exc
