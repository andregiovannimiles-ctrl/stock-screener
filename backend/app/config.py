import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("JWT_SECRET", "dev-only-secret-change-me-in-production-please")
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "12"))
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    # Set to http://localhost:8000 for DynamoDB Local; leave blank for real AWS.
    DYNAMODB_ENDPOINT = os.getenv("DYNAMODB_ENDPOINT") or None
    USERS_TABLE = os.getenv("USERS_TABLE", "StockApp_Users")
    FAVORITES_TABLE = os.getenv("FAVORITES_TABLE", "StockApp_Favorites")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "300"))
    # Serve built-in sample data instead of calling Yahoo (offline demos)
    USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "false").lower() in ("1", "true", "yes")
