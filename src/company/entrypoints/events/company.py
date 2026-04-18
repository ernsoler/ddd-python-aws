from typing import Any, Dict

import pydantic

from src.shared import logging as app_logging

_LOGGER = app_logging.get_lambda_logger()


class _EventBridgeEnvelope(pydantic.BaseModel):
    source: str
    detail_type: str = pydantic.Field(alias="detail-type", default="")
    detail: Dict[str, Any] = pydantic.Field(default_factory=dict)


def handler(event: Dict[str, Any], context: Any) -> None:
    try:
        envelope = _EventBridgeEnvelope.model_validate(event)
        _LOGGER.info(
            "CompanyEventsListener received event",
            extra={"source": envelope.source, "detail_type": envelope.detail_type},
        )
        # TODO: implement projection / read-model updates from domain events
    except pydantic.ValidationError as ex:
        _LOGGER.error("Invalid EventBridge payload received")
        raise ValueError("Invalid event payload") from ex
    except Exception as ex:
        _LOGGER.exception("Unexpected error in CompanyEventsListener")
        raise
