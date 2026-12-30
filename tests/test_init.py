"""Tests for the integration setup."""

import asyncio
from types import SimpleNamespace

from custom_components.ha_irrigation_integration import async_setup


def test_async_setup() -> None:
    """Test that the integration can be set up."""
    previous_policy = asyncio.get_event_loop_policy()
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        hass = SimpleNamespace(data={})
        assert asyncio.run(async_setup(hass, {}))
    finally:
        asyncio.set_event_loop_policy(previous_policy)
