import pytest
import mock
from moto import mock_aws
from src.shared.adapters import unit_of_work
from src.shared import base_types
from src.shared.adapters.persistence import commons as persistence_commons


@pytest.mark.unittest
def test_should_TransitionTypes_are_correct_values() -> None:
    assert unit_of_work.TransactionType.SINGLE == "SINGLE"
    assert unit_of_work.TransactionType.BATCH == "BATCH"
    assert unit_of_work.TransactionType.NONE == "NONE"


####### DynamoDB UnitOfWork #######################################
@pytest.fixture
def dynamodb_uow() -> unit_of_work.DynamoDbUnitOfWork:
    with mock_aws():
        yield unit_of_work.DynamoDbUnitOfWork()


@pytest.mark.unittest
def test_should_DynamoDb_uow_init_successfuly(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork,
) -> None:
    assert dynamodb_uow._session
    assert isinstance(dynamodb_uow._session, unit_of_work.DefaultDynamoDBSession)
    assert dynamodb_uow._transaction_type == unit_of_work.TransactionType.NONE


@pytest.mark.unittest
def test_transaction_context_create_successfuly(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork,
) -> None:
    with mock.patch.object(
        dynamodb_uow, "commit", return_value=None
    ) as commit_mock_method:
        with dynamodb_uow.transaction():
            assert dynamodb_uow._transaction_type == unit_of_work.TransactionType.SINGLE
    assert dynamodb_uow._transaction_type == unit_of_work.TransactionType.NONE
    commit_mock_method.assert_called_once


@pytest.mark.unittest
def test_should_batch_context_create_successfuly(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork,
):
    with mock.patch.object(
        dynamodb_uow, "commit", return_value=None
    ) as commit_mock_method:
        with dynamodb_uow.batch():
            assert dynamodb_uow._transaction_type == unit_of_work.TransactionType.BATCH
    assert dynamodb_uow._transaction_type == unit_of_work.TransactionType.NONE
    commit_mock_method.assert_called_once


@pytest.mark.unittest
def test_should_commit_single_transaction_successfuly(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork, mocker
) -> None:
    dynamodb_uow._transaction_type = unit_of_work.TransactionType.SINGLE
    mock_execute_single = mocker.patch.object(
        dynamodb_uow._session, "execute_in_single_transaction"
    )
    dynamodb_uow.commit()
    mock_execute_single.assert_called_once()


@pytest.mark.unittest
def test_should_commit_batch_transaction_successfuly(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork, mocker
) -> None:
    dynamodb_uow._transaction_type = unit_of_work.TransactionType.BATCH
    mock_execute_batch = mocker.patch.object(
        dynamodb_uow._session, "execute_in_batch_transaction"
    )
    dynamodb_uow.commit()
    mock_execute_batch.assert_called_once()


@pytest.mark.unittest
def test_commit_with_none_type_raises(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork,
) -> None:
    with pytest.raises(unit_of_work.UnknownTransactionTypeError):
        dynamodb_uow.commit()


@pytest.mark.unittest
def test_publish_events_accumulates(
    dynamodb_uow: unit_of_work.DynamoDbUnitOfWork,
) -> None:
    class _FakeEvent(base_types.DomainEvent):
        domain_name: str = "test"

    event1 = _FakeEvent()
    event2 = _FakeEvent()
    dynamodb_uow.publish_events([event1])
    dynamodb_uow.publish_events([event2])
    assert len(dynamodb_uow._events_to_publish) == 2


@pytest.mark.unittest
def test_events_cleared_after_transaction(uow: unit_of_work.UnitOfWork) -> None:
    class _FakeEvent(base_types.DomainEvent):
        domain_name: str = "test"

    uow.publish_events([_FakeEvent()])
    with uow.transaction():
        pass
    assert uow._events_to_publish == []
