# AWS Healthcare Capstone — Secure Document Intake (Synthetic Data Only)

Project 6 of a six-project AWS training plan: a HIPAA-conscious secure
document-intake design for a behavioral-health clinic workflow, built
from the pieces of Projects 1–5. **No real patient data was used at any
point — fake test files only. This is design practice, not a production
healthcare system.**

## Architecture

```
Client -> API Gateway HTTP API  GET /upload-url?filename=test.txt
       -> Lambda clinic-intake-api (validates name, signs link)
       -> returns presigned S3 upload URL (expires in 5 minutes)
Client -> uploads file directly to private S3 bucket incoming/
CloudWatch alarm clinic-intake-errors -> SNS email alert
```

The file never passes through Lambda. Lambda only checks the file name
and signs a short-lived, single-purpose upload link.

## What was built

- Private S3 bucket with Block Public Access on, versioning enabled,
  and default SSE-S3 encryption at rest.
- Lambda function (Python) that accepts only simple `.txt` file names,
  rejects folder paths, and generates a presigned `PutObject` URL
  scoped to the `incoming/` prefix, expiring in 300 seconds.
- Least-privilege IAM role: `s3:PutObject` on `incoming/*` only —
  no read, list, or delete permission — plus basic Lambda logging.
- API Gateway HTTP API route `GET /upload-url`.
- CloudWatch alarm on Lambda errors (>= 1 in 5 minutes, missing data
  treated as not breaching) notifying an SNS email topic.
- Region us-east-2 (Ohio), AWS Free plan; near-zero cost at lab size.

## HIPAA-conscious design notes

- **Encryption in transit:** HTTPS for the API and the presigned upload.
- **Encryption at rest:** S3 default encryption; a production design
  would evaluate SSE-KMS with a customer-managed key and key policies.
- **Least privilege:** the function can only write under one prefix of
  one bucket. It cannot read files back, so a compromised function
  cannot expose stored documents.
- **No PHI in logs:** file names and contents are never logged.
- **Audit:** a production design would enable CloudTrail data events
  for the bucket and review access regularly.
- **Authentication gap (lab only):** this endpoint has no login. A real
  system must authenticate and authorize the user before issuing an
  upload link, and would add malware scanning and retention rules.
- **BAA:** real protected health information on AWS requires a signed
  Business Associate Agreement and HIPAA-eligible services configured
  to the HIPAA security rule. None of that applies to this synthetic
  lab, and no real data may be uploaded to it.

## Verification

- Bucket created private (Block Public Access on) with versioning
  enabled and SSE-S3 default encryption, checked in bucket Properties.
- `GET /upload-url?filename=test.txt` returned a presigned URL
  (5-minute expiry; the URL itself is never committed or screenshotted).
- Fake `test.txt` uploaded through the presigned URL with
  **StatusCode 200** and verified in the console under
  `incoming/test.txt`.
- CloudWatch alarm `clinic-intake-errors` created on Lambda errors
  (>= 1 in 5 minutes) with SNS email notification.

## Troubleshooting notes

The first upload tests returned **403 Forbidden**. Working through it
in order: confirmed the IAM policy allowed exactly
`s3:PutObject` on `incoming/*`; aligned the Lambda S3 client to the
bucket region (us-east-2) with SigV4 signing; removed the signed
`ContentType` so the upload request matched the signature exactly;
and checked bucket default encryption (SSE-S3, so no KMS key
permission was needed). A diagnostic PowerShell run that printed the
full S3 error body then succeeded with StatusCode 200, and the object
was verified in the bucket. Lesson: a presigned URL is a signature
over exact request details — region, headers, and permissions must
all match, and the error body tells you more than the status code.

## Lessons

- Presigned URLs delegate one narrow action for a few minutes instead
  of handing out credentials.
- Security is layered: private bucket, narrow IAM, short expiry,
  input validation, and monitoring each cover a different failure.
- Healthcare design starts with what must never happen — real data in
  the wrong place — and builds the controls around that.

## Resume bullet earned

"Designed and built HIPAA-conscious secure document-intake capstone on
AWS: private versioned S3 bucket, Lambda-generated presigned upload
URLs via API Gateway, least-privilege IAM scoped to one prefix,
CloudWatch error alarm with SNS alerting; documented BAA/encryption/
audit design considerations (synthetic data only)."
## Version 2 — Authenticated, event-driven intake

Version 2 extends the capstone from an open upload endpoint to an authenticated, event-driven pipeline. Synthetic data only.

### What was added

- **Amazon Cognito user pool** with email sign-in and self-registration disabled; only admin-created users can sign in.
- **API Gateway JWT authorizer** on `GET /upload-url`, validating tokens issued by the Cognito user pool for the registered app client.
- **S3 event notification** on the `incoming/` prefix sending ObjectCreated events to Amazon SQS.
- **SQS queue with dead-letter queue**: messages that fail processing three times are moved to the DLQ for inspection instead of being lost.
- **Processor Lambda** (`processor_function.py`) triggered by SQS. It logs event metadata only (bucket, key, size, event time) and never opens the uploaded file. Its IAM role can consume from the queue and write logs — it has no S3 permission at all.
- **CloudWatch alarms** on processor errors and DLQ depth, notifying through SNS email.

### Verified behavior

- Request without a token: **401 Unauthorized**.
- Request with a valid Cognito ID token: **200**, presigned upload URL returned, file uploaded to `incoming/`.
- Upload event flowed S3 → SQS → processor Lambda; CloudWatch Logs show the `intake_received` entry with bucket, key, size, and event time.

### Design notes

- Least privilege throughout: the upload Lambda can only sign uploads to `incoming/`; the processor can only read queue messages and write logs.
- The queue decouples upload from processing, so a processor failure retries safely and eventually lands in the DLQ rather than dropping the event.
- No tokens, passwords, presigned URLs, or account IDs are stored in this repository.

