import os
import pytest
import mock
from src.shared.adapters.persistence.dynamodb_repository import DynamoDbRepository
from src.shared.adapters.unit_of_work import DuplicateWriteOperationsError
from src.shared.adapters import unit_of_work
from src.shared import base_types


class MockEntityId(base_types.EntityId):
    value: str


class MockEntity(base_types.RootEntity):
    id: MockEntityId


@pytest.fixture(scope="function")
def item_mock() -> MockEntity:
    return MockEntity(id=MockEntityId(value="123"))


@pytest.fixture(scope="function")
def dynamodb_repository_instance(uow: unit_of_work.UnitOfWork) -> DynamoDbRepository:
    return DynamoDbRepository(
        session=uow.session,
        table_name=os.environ["AGGREGATE_COMPANY_TABLE_NAME"],
        entity_type=MockEntity,
    )


@pytest.mark.unittest
def test_dynamodb_put(
    uow: unit_of_work.UnitOfWork,
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
):
    with uow.transaction():
        dynamodb_repository_instance.put(item_mock)
    record_registred = dynamodb_repository_instance.find_by_id(id=item_mock.id)
    assert record_registred


@pytest.mark.unittest
def test_should_dynamodb_find_by_id_return_item(
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
) -> None:
    dynamodb_repository_instance.get_by_id = mock.MagicMock(return_value=item_mock)
    result = dynamodb_repository_instance.find_by_id(item_mock.id)
    dynamodb_repository_instance.get_by_id.assert_called_once_with(id=item_mock.id)
    assert result == item_mock


@pytest.mark.unittest
def test_should_dynamodb_find_by_id_return_None_if_item_not_exist(
    dynamodb_repository_instance: DynamoDbRepository, item_mock: MockEntity
) -> None:
    dynamodb_repository_instance.get_by_id = mock.MagicMock(
        side_effect=ValueError("Error")
    )
    result = dynamodb_repository_instance.find_by_id(item_mock.id)
    dynamodb_repository_instance.get_by_id.assert_called_once_with(id=item_mock.id)
    assert result is None


@pytest.mark.unittest
def test_get_by_id_raises_when_item_not_found(
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
) -> None:
    with pytest.raises(ValueError, match="Requested item not found"):
        dynamodb_repository_instance.get_by_id(item_mock.id)


@pytest.mark.unittest
def test_get_all_returns_stored_items(
    uow: unit_of_work.UnitOfWork,
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
) -> None:
    with uow.transaction():
        dynamodb_repository_instance.put(item_mock)
    items = list(dynamodb_repository_instance.get_all())
    assert len(items) == 1
    assert items[0].id.value == item_mock.id.value


@pytest.mark.unittest
def test_duplicate_put_raises_error(
    uow: unit_of_work.UnitOfWork,
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
) -> None:
    with pytest.raises(DuplicateWriteOperationsError):
        with uow.transaction():
            dynamodb_repository_instance.put(item_mock)
            dynamodb_repository_instance.put(item_mock)


@pytest.mark.unittest
def test_update_item_succeeds(
    uow: unit_of_work.UnitOfWork,
    dynamodb_repository_instance: DynamoDbRepository,
    item_mock: MockEntity,
) -> None:
    with uow.transaction():
        dynamodb_repository_instance.put(item_mock)
    with uow.transaction():
        dynamodb_repository_instance.update(item_mock)
    result = dynamodb_repository_instance.find_by_id(item_mock.id)
    assert result is not None
