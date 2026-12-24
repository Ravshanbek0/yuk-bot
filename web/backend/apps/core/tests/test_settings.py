import importlib

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.settings.base import validate_data_source


def test_demo_is_the_supported_data_source() -> None:
    assert validate_data_source("demo") == "demo"


@pytest.mark.parametrize("value", ["bot_db", "", "DEMO", "telegram"])
def test_any_other_data_source_fails_at_startup(value: str) -> None:
    with pytest.raises(ImproperlyConfigured, match="not supported"):
        validate_data_source(value)


def test_production_refuses_a_placeholder_or_short_secret_key() -> None:
    # The test environment's key is short on purpose, so importing prod must fail.
    with pytest.raises(ImproperlyConfigured, match="placeholder or too short"):
        importlib.import_module("config.settings.prod")
