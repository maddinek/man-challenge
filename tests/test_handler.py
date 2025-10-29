import json
import os
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from handler import handler, handle_api_request


class TestCriticalOnly:

    @patch.dict(os.environ, {'ITEMS_TABLE': 'test-table', 'REPORTS_BUCKET': 'test-bucket'})
    def test_handler_routing_is_correct(self):
        api_event = {'httpMethod': 'POST', 'body': '{"name":"test"}'}
        with patch('handler.handle_api_request') as mock_api:
            mock_api.return_value = {'statusCode': 201}
            handler(api_event, {})
            mock_api.assert_called_once_with(api_event)

        schedule_event = {'source': 'aws.events'}
        with patch('handler.handle_scheduled_summary') as mock_summary:
            mock_summary.return_value = {'statusCode': 200}
            handler(schedule_event, {})
            mock_summary.assert_called_once_with(schedule_event)

    @patch('handler.dynamodb')
    @patch.dict(os.environ, {'ITEMS_TABLE': 'test-table'})
    def test_items_actually_save_to_database(self, mock_dynamodb):
        mock_table = Mock()
        mock_dynamodb.Table.return_value = mock_table

        event = {'httpMethod': 'POST', 'body': '{"name":"Critical Item","amount":99.99}'}
        response = handle_api_request(event)

        assert response['statusCode'] == 201, "Must return success to user"
        mock_table.put_item.assert_called_once()
        saved_item = mock_table.put_item.call_args[1]['Item']
        assert saved_item['name'] == 'Critical Item', "Item data must be preserved"
        assert 'id' in saved_item, "Item must have an ID for retrieval"