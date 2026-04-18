import os
import pytest
import boto3
from moto import mock_aws
from src.shared.adapters import unit_of_work
from tests.src.fake_shared_adapters import FakeEventBridgePublisher

# Table/bus config mirrors serverless.yml exactly
_TABLE_NAME = "company-aggregate-table"
_TABLE_KEY = "id._key"
_EVENT_BUS_NAME = "company-event-bus"
_REGION = "us-east-1"


def pytest_configure(config: pytest.Config) -> None:
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = _REGION
    os.environ["AWS_REGION"] = _REGION
    os.environ["AGGREGATE_COMPANY_TABLE_NAME"] = _TABLE_NAME
    os.environ["AGGREGATE_COMPANY_TABLE_KEY_NAME"] = _TABLE_KEY
    os.environ[
        "EVENT_BRIDGE_TOPIC_ARN"
    ] = f"arn:aws:events:{_REGION}:123456789012:event-bus/{_EVENT_BUS_NAME}"
    os.environ["BACKOFF_DEFAULT_TRIES"] = "1"
    os.environ["BACKOFF_DEFAULT_MAX_TIME"] = "1"


def _create_company_table() -> None:
    """Create DynamoDB table with the exact schema defined in serverless.yml."""
    boto3.client("dynamodb", region_name=_REGION).create_table(
        TableName=_TABLE_NAME,
        BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[
            {"AttributeName": _TABLE_KEY, "AttributeType": "S"}
        ],
        KeySchema=[{"AttributeName": _TABLE_KEY, "KeyType": "HASH"}],
        StreamSpecification={
            "StreamEnabled": True,
            "StreamViewType": "NEW_AND_OLD_IMAGES",
        },
    )


def _create_event_bus() -> None:
    """Create EventBridge bus matching serverless.yml Resources."""
    boto3.client("events", region_name=_REGION).create_event_bus(
        Name=_EVENT_BUS_NAME
    )


@pytest.fixture
def uow() -> unit_of_work.DynamoDbUnitOfWork:
    with mock_aws():
        _create_company_table()
        _create_event_bus()
        uow_instance = unit_of_work.DynamoDbUnitOfWork()
        uow_instance._message_bus_client = FakeEventBridgePublisher()
        yield uow_instance
