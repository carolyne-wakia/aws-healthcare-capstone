import json
import logging
from urllib.parse import unquote_plus

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    """Process S3 ObjectCreated events delivered through SQS.

    Logs event metadata only (bucket, key, size, time).
    Never opens the uploaded file and never logs file contents.
    A malformed message raises, so SQS retries it and it
    eventually lands in the dead-letter queue for inspection.
    """
    processed = 0

    for record in event.get("Records", []):
        body = json.loads(record["body"])

        # S3 sends a one-time test event when a notification is set up.
        if body.get("Event") == "s3:TestEvent":
            logger.info("s3_test_event bucket=%s", body.get("Bucket"))
            continue

        for s3_record in body["Records"]:
            bucket = s3_record["s3"]["bucket"]["name"]
            key = unquote_plus(s3_record["s3"]["object"]["key"])
            size = s3_record["s3"]["object"].get("size")
            event_time = s3_record.get("eventTime")

            if not key.startswith("incoming/"):
                logger.warning("unexpected_prefix bucket=%s key=%s", bucket, key)
                continue

            logger.info(
                "intake_received bucket=%s key=%s size=%s event_time=%s",
                bucket,
                key,
                size,
                event_time,
            )
            processed += 1

    return {"processed": processed}
