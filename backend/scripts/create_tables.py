"""Create the DynamoDB tables + GSIs. Safe to run more than once.

    python -m scripts.create_tables
"""
from app.config import Config
from app.services.repository import create_tables, make_resource

if __name__ == "__main__":
    resource = make_resource(Config.DYNAMODB_ENDPOINT, Config.AWS_REGION)
    create_tables(resource, Config.USERS_TABLE, Config.FAVORITES_TABLE)
    print("Tables ready:", [t.name for t in resource.tables.all()])
