# CCE Items API - CDK Version

Serverless API for item ingestion with weekly summary reports. Uses AWS CDK for infrastructure.

## Architecture

```
API Gateway → Lambda → DynamoDB
EventBridge → Lambda → S3
```

## Setup

Install dependencies:
```bash
npm install -g aws-cdk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r cdk-requirements.txt
```

Bootstrap CDK:
```bash
cdk bootstrap
```

## Deploy

```bash
cdk deploy
```

## Test

```bash
pip install -r test-requirements.txt
pytest tests/ -v
```

## Usage

```bash
curl -X POST https://[api-url]/items \
  -H 'Content-Type: application/json' \
  -d '{"name":"Example","amount":99.99}'
```

## Config

- Region: eu-central-1
- Runtime: Python 3.11

## CI/CD Variables

Required:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_SESSION_TOKEN`
- `AWS_ACCOUNT_ID`
