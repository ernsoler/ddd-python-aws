import pytest
from src.shared import base_types
from src.employee.domain import aggregate, events


def _make_employee() -> aggregate.Employee:
    return aggregate.Employee.create(
        name="Employee test",
        email="employee_test@gmail.com",
        company_id="test_company",
    )


@pytest.mark.unittest
def test_should_create_Employee_successfuly() -> None:
    employee = _make_employee()
    assert employee
    assert employee.is_actived()
    assert len(employee.events) == 1
    event = employee.events[0]
    assert isinstance(event, events.EmployeeCreated)


@pytest.mark.unittest
def test_should_create_employee_event_fields() -> None:
    employee = _make_employee()
    event = employee.events[0]
    assert isinstance(event, events.EmployeeCreated)
    assert event.name == "Employee test"
    assert event.company_id == "test_company"


@pytest.mark.unittest
def test_should_inactivate_employee() -> None:
    employee = _make_employee()
    employee.pull_events()
    employee.inactive()
    assert employee.is_inactived()
    assert not employee.is_actived()
    assert len(employee.events) == 1
    assert isinstance(employee.events[0], events.EmployeeDisabled)


@pytest.mark.unittest
def test_should_block_employee() -> None:
    employee = _make_employee()
    employee.pull_events()
    employee.block()
    assert employee.is_blocked()
    assert not employee.is_actived()
    assert len(employee.events) == 1
    assert isinstance(employee.events[0], events.EmployeeBlocked)


@pytest.mark.unittest
def test_should_reactivate_employee() -> None:
    employee = _make_employee()
    employee.inactive()
    employee.pull_events()
    employee.active()
    assert employee.is_actived()
    assert isinstance(employee.events[0], events.EmployeeActivated)


@pytest.mark.unittest
def test_state_transitions_update_last_update_timestamp() -> None:
    employee = _make_employee()
    before = employee.last_update
    employee.inactive()
    assert employee.last_update.time_ns >= before.time_ns


@pytest.mark.unittest
def test_pull_events_drains_list() -> None:
    employee = _make_employee()
    first = employee.pull_events()
    assert len(first) == 1
    assert employee.pull_events() == []
