import pytest
from src.company.service import commands, company as service, exceptions
from src.shared.adapters import unit_of_work
from tests.src.fake_shared_adapters import FakeEventBridgePublisher


def _make_command(**kwargs) -> commands.CreateCompany:
    defaults = {"name": "Acme Corp", "address": "123 Main St", "country": "USA"}
    return commands.CreateCompany(**{**defaults, **kwargs})


@pytest.mark.unittest
def test_create_company_succeeds(uow: unit_of_work.UnitOfWork) -> None:
    service.create_new_company(uow=uow, input=_make_command())
    company = service.get_company_by_id(uow=uow, input="Acme Corp")
    assert company.name == "Acme Corp"
    assert company.is_enabled()


@pytest.mark.unittest
def test_create_company_already_exists_raises(uow: unit_of_work.UnitOfWork) -> None:
    service.create_new_company(uow=uow, input=_make_command())
    with pytest.raises(exceptions.CompanyAlredyExistError):
        service.create_new_company(uow=uow, input=_make_command())


@pytest.mark.unittest
def test_get_company_by_id_not_found_raises(uow: unit_of_work.UnitOfWork) -> None:
    with pytest.raises(ValueError):
        service.get_company_by_id(uow=uow, input="nonexistent")


@pytest.mark.unittest
def test_create_company_publishes_domain_event(uow: unit_of_work.UnitOfWork) -> None:
    service.create_new_company(uow=uow, input=_make_command())
    publisher: FakeEventBridgePublisher = uow._message_bus_client
    assert len(publisher.events_published) == 1
    assert publisher.events_published[0]["Source"] == "Company"


@pytest.mark.unittest
def test_create_company_with_invalid_country_raises(uow: unit_of_work.UnitOfWork) -> None:
    with pytest.raises(Exception):
        service.create_new_company(uow=uow, input=_make_command(country="INVALID"))
