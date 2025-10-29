import json
import os
from datetime import datetime, timedelta
from uuid import uuid4
import boto3
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
s3 = boto3.client('s3')

def handler(event, context):
    # Route based on event type
    if 'httpMethod' in event:
        return handle_api_request(event)
    else:
        return handle_scheduled_summary(event)

def handle_api_request(event):
    try:
        body = json.loads(event.get('body', '{}'))

        if not body.get('name'):
            return {'statusCode': 400, 'body': json.dumps({'error': 'name required'})}

        table = dynamodb.Table(os.environ['ITEMS_TABLE'])
        item = {
            'id': str(uuid4()),
            'pk': 'ITEM',
            'name': body['name'],
            'amount': Decimal(str(body.get('amount', 0))),
            'created_at': datetime.utcnow().isoformat(),
            'metadata': body.get('metadata', {})
        }

        table.put_item(Item=item)

        # Convert for JSON
        item['amount'] = float(item['amount'])

        return {
            'statusCode': 201,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps(item)
        }
    except Exception as e:
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

def handle_scheduled_summary(event):
    try:
        table = dynamodb.Table(os.environ['ITEMS_TABLE'])
        bucket = os.environ['REPORTS_BUCKET']

        week_ago = (datetime.utcnow() - timedelta(days=7)).isoformat()

        response = table.query(
            IndexName='pk-created_at-index',
            KeyConditionExpression='pk = :pk AND created_at > :date',
            ExpressionAttributeValues={
                ':pk': 'ITEM',
                ':date': week_ago
            }
        )

        items = response.get('Items', [])

        summary = {
            'week_ending': datetime.utcnow().isoformat(),
            'total_items': len(items),
            'total_amount': sum(float(item.get('amount', 0)) for item in items),
            'items': [{
                'id': item['id'],
                'name': item['name'],
                'amount': float(item.get('amount', 0)),
                'created_at': item['created_at']
            } for item in items]
        }

        key = f"summaries/{datetime.utcnow().strftime('%Y-%m-%d')}.json"
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=json.dumps(summary, indent=2),
            ContentType='application/json'
        )

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': f'Summary generated: {len(items)} items',
                's3_key': key
            })
        }
    except Exception as e:
        print(f"Summary generation failed: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}