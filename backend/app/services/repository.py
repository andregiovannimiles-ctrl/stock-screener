"""DynamoDB data access.

Tables
------
Users
    PK  username (S)
Favorites
    PK  user_id (S)      -> each user only ever sees their own favorites
    SK  symbol  (S)
    GSI UserIndustryIndex: PK user_id, SK industry
        -> "give me this user's favorites in Healthcare" is a single Query,
           not a Scan + filter.
    GSI IndustryIndex: PK industry, SK symbol
        -> "what has anyone favorited in Auto Manufacturers" (community view).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

USER_INDUSTRY_INDEX = "UserIndustryIndex"
INDUSTRY_INDEX = "IndustryIndex"


class UserExistsError(Exception):
    pass


def make_resource(endpoint_url: Optional[str], region: str):
    kwargs = {"region_name": region}
    if endpoint_url:  # DynamoDB Local
        kwargs.update(endpoint_url=endpoint_url, aws_access_key_id="local", aws_secret_access_key="local")
    return boto3.resource("dynamodb", **kwargs)


def create_tables(resource, users_table: str, favorites_table: str) -> None:
    """Idempotently create both tables (used by scripts/create_tables.py and tests)."""
    existing = {t.name for t in resource.tables.all()}
    if users_table not in existing:
        resource.create_table(
            TableName=users_table,
            KeySchema=[{"AttributeName": "username", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "username", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        ).wait_until_exists()
    if favorites_table not in existing:
        resource.create_table(
            TableName=favorites_table,
            KeySchema=[
                {"AttributeName": "user_id", "KeyType": "HASH"},
                {"AttributeName": "symbol", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "user_id", "AttributeType": "S"},
                {"AttributeName": "symbol", "AttributeType": "S"},
                {"AttributeName": "industry", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": USER_INDUSTRY_INDEX,
                    "KeySchema": [
                        {"AttributeName": "user_id", "KeyType": "HASH"},
                        {"AttributeName": "industry", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": INDUSTRY_INDEX,
                    "KeySchema": [
                        {"AttributeName": "industry", "KeyType": "HASH"},
                        {"AttributeName": "symbol", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        ).wait_until_exists()


def _query_all(table, **kwargs) -> list[dict]:
    items, resp = [], table.query(**kwargs)
    items.extend(resp.get("Items", []))
    while "LastEvaluatedKey" in resp:
        resp = table.query(ExclusiveStartKey=resp["LastEvaluatedKey"], **kwargs)
        items.extend(resp.get("Items", []))
    return items


class UserRepository:
    def __init__(self, resource, table_name: str):
        self.table = resource.Table(table_name)

    def create(self, username: str, password_hash: str) -> dict:
        item = {
            "username": username,
            "password_hash": password_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            self.table.put_item(Item=item, ConditionExpression="attribute_not_exists(username)")
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise UserExistsError(username) from exc
            raise
        return item

    def get(self, username: str) -> Optional[dict]:
        return self.table.get_item(Key={"username": username}).get("Item")


class FavoritesRepository:
    def __init__(self, resource, table_name: str):
        self.table = resource.Table(table_name)

    def add(self, user_id: str, symbol: str, name: str, industry: str, sector: str) -> dict:
        item = {
            "user_id": user_id,
            "symbol": symbol,
            "name": name,
            "industry": industry or "Other",
            "sector": sector or "Other",
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
        self.table.put_item(Item=item)  # put is idempotent: re-favoriting just refreshes it
        return item

    def remove(self, user_id: str, symbol: str) -> bool:
        resp = self.table.delete_item(Key={"user_id": user_id, "symbol": symbol}, ReturnValues="ALL_OLD")
        return "Attributes" in resp

    def list_for_user(self, user_id: str, industry: Optional[str] = None) -> list[dict]:
        if industry:
            return _query_all(
                self.table,
                IndexName=USER_INDUSTRY_INDEX,
                KeyConditionExpression=Key("user_id").eq(user_id) & Key("industry").eq(industry),
            )
        return _query_all(self.table, KeyConditionExpression=Key("user_id").eq(user_id))

    def industries_for_user(self, user_id: str) -> list[str]:
        return sorted({f["industry"] for f in self.list_for_user(user_id)})

    def list_by_industry(self, industry: str) -> list[dict]:
        """All users' favorites in one industry (uses the IndustryIndex GSI)."""
        return _query_all(self.table, IndexName=INDUSTRY_INDEX, KeyConditionExpression=Key("industry").eq(industry))
