import pytest
from src.shared import base_types
from src.company.domain import aggregate, events


@pytest.mark.unittest
def test_should_create_new_company() -> None:
    company = aggregate.Company.create(
        name="TEST", address="test address", country=base_types.Country.USA
    )
    assert issubclass(aggregate.Company, base_types.DomainAggregate)
    assert isinstance(company.events[0], events.CompanyCreated)
    assert company.is_enabled()


@pytest.mark.unittest
def test_should_disable_company() -> None:
    company = aggregate.Company.create(
        name="TEST", address="test address", country=base_types.Country.USA
    )
    company.disable()
    assert company.is_disabled()
    assert not company.is_enabled()


@pytest.mark.unittest
def test_should_enable_company_after_disable() -> None:
    company = aggregate.Company.create(
        name="TEST", address="test address", country=base_types.Country.USA
    )
    company.disable()
    company.enable()
    assert company.is_enabled()
    assert not company.is_disabled()


@pytest.mark.unittest
def test_disable_updates_last_update_timestamp() -> None:
    company = aggregate.Company.create(
        name="TEST", address="test address", country=base_types.Country.USA
    )
    before = company.last_update
    company.disable()
    assert company.last_update.time_ns >= before.time_ns


@pytest.mark.unittest
def test_pull_events_drains_event_list() -> None:
    company = aggregate.Company.create(
        name="TEST", address="test address", country=base_types.Country.USA
    )
    first_pull = company.pull_events()
    assert len(first_pull) == 1
    assert isinstance(first_pull[0], events.CompanyCreated)

    second_pull = company.pull_events()
    assert second_pull == []
    assert company.events == []


@pytest.mark.unittest
def test_create_company_event_fields() -> None:
    company = aggregate.Company.create(
        name="Acme", address="123 St", country=base_types.Country.ARG
    )
    event = company.events[0]
    assert isinstance(event, events.CompanyCreated)
    assert event.company_id == "Acme"
    assert event.name == "Acme"
    assert event.country == base_types.Country.ARG
