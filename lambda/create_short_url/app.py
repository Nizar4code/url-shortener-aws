import json
import os
import secrets
import string
from datetime import datetime, timezone
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
ALPHABET = string.ascii_letters + string.digits  # base62
CODE_LENGTH = 6
MAX_ATTEMPTS = 5


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def is_valid_url(url):
    if not isinstance(url, str) or len(url) > 2048:
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return response(400, {"error": "Body must be valid JSON"})

    long_url = body.get("url") if isinstance(body, dict) else None
    if not is_valid_url(long_url):
        return response(400, {"error": "Field 'url' must be a valid http(s) URL"})

    for _ in range(MAX_ATTEMPTS):
        code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))

        try:
            TABLE.put_item(
                Item={
                    "code": code,
                    "long_url": long_url,
                    "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
                ConditionExpression="attribute_not_exists(code)",
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                continue
            raise

        print(json.dumps({"action": "create", "code": code}))
        domain = event["requestContext"]["domainName"]
        return response(201, {"code": code, "short_url": f"https://{domain}/{code}", "long_url": long_url})

    return response(500, {"error": "Could not generate a unique code, please try again"})