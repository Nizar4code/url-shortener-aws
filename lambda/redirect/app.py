import json
import os
import re

import boto3

TABLE = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
CODE_PATTERN = re.compile(r"[A-Za-z0-9]{6}")


def not_found():
    return {"statusCode": 404, "headers": {"Content-Type": "text/plain"}, "body": "Short link not found"}


def handler(event, context):
    code = (event.get("pathParameters") or {}).get("code")
    
    if not isinstance(code, str) or not CODE_PATTERN.fullmatch(code):
        return not_found()

    item = TABLE.get_item(Key={"code": code}, ProjectionExpression="long_url").get("Item")
    if not item:
        return not_found()

    print(json.dumps({"action": "redirect", "code": code}))
    return {"statusCode": 301, "headers": {"Location": item["long_url"]}}