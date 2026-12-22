import json
import os
import re

import boto3
from botocore.config import Config

s3 = boto3.client("s3", region_name="us-east-2", config=Config(signature_version="s3v4"))
BUCKET = os.environ["BUCKET_NAME"]


def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}
    raw_name = params.get("filename", "test.txt")
    filename = os.path.basename(raw_name)
    if not re.fullmatch(r"[A-Za-z0-9._-]+\.txt", filename):
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Use a simple .txt file name, e.g. test.txt"}),
        }
    key = f"incoming/{filename}"
    upload_url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=300,
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {"upload_url": upload_url, "key": key, "expires_in_seconds": 300}
        ),
    }
