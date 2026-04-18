from typing import Any, Dict

import pydantic

from src.company.service import commands, company as services
from src.shared import logging as app_logging
from src.shared.adapters import unit_of_work

_LOGGER = app_logging.get_lambda_logger()


class _CreateCompanyRequest(pydantic.BaseModel):
    name: str = pydantic.Field(..., min_length=1, max_length=100)
    address: str = pydantic.Field(..., min_length=1, max_length=200)
    country: str = pydantic.Field(..., min_length=2, max_length=3)


class _GetCompanyRequest(pydantic.BaseModel):
    id: str = pydantic.Field(..., min_length=1, max_length=100)


def handler(event: Dict[str, Any], context: Any) -> None:
    try:
        request = _CreateCompanyRequest.model_validate(event)
        uow = unit_of_work.DynamoDbUnitOfWork()
        create_company_command = commands.CreateCompany(
            name=request.name,
            address=request.address,
            country=request.country,
        )
        services.create_new_company(uow=uow, input=create_company_command)
        _LOGGER.info("Company created successfully", extra={"name": request.name})
    except pydantic.ValidationError as ex:
        _LOGGER.error("Invalid input for CreateCompany handler")
        raise ValueError("Invalid input") from ex
    except Exception as ex:
        _LOGGER.exception("Unexpected error in CreateCompany handler")
        raise


def handler_get_company(event: Dict[str, Any], context: Any) -> None:
    try:
        request = _GetCompanyRequest.model_validate(event)
        uow = unit_of_work.DynamoDbUnitOfWork()
        company = services.get_company_by_id(uow=uow, input=request.id)
        _LOGGER.info("Company retrieved successfully", extra={"id": request.id})
        return company.model_dump()
    except pydantic.ValidationError as ex:
        _LOGGER.error("Invalid input for GetCompanyById handler")
        raise ValueError("Invalid input") from ex
    except Exception as ex:
        _LOGGER.exception("Unexpected error in GetCompanyById handler")
        raise
