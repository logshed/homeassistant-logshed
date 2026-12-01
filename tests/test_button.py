"""Tests for LogShed button platform."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.logshed.api import (
    LogShedApiClient,
    LogShedAuthInfo,
    LogShedBadRequest,
    LogShedConflict,
    LogShedOperationTimeout,
    LogShedRateLimited,
)

from .conftest import setup_integration


async def _setup_enabled_buttons(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Set up the button platform and enable both disabled-by-default button entities."""
    await setup_integration(hass, mock_config_entry, mock_api_client, [Platform.BUTTON])
    ent_reg = er.async_get(hass)
    for entity_id in ("button.logshed_prune_database", "button.logshed_vacuum_database"):
        ent_reg.async_update_entity(entity_id, disabled_by=None)
    with (
        patch(
            "custom_components.logshed.LogShedApiClient",
            return_value=mock_api_client,
        ),
        patch("custom_components.logshed.PLATFORMS", [Platform.BUTTON]),
    ):
        await hass.config_entries.async_reload(mock_config_entry.entry_id)
        await hass.async_block_till_done()


async def test_buttons_disabled_by_default(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test prune and vacuum buttons are registered as disabled by default."""
    await setup_integration(hass, mock_config_entry, mock_api_client, [Platform.BUTTON])
    ent_reg = er.async_get(hass)
    for entity_id in ("button.logshed_prune_database", "button.logshed_vacuum_database"):
        entry = ent_reg.async_get(entity_id)
        assert entry is not None
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert hass.states.get(entity_id) is None


async def test_button_press_success(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test pressing prune and vacuum buttons successfully."""
    await _setup_enabled_buttons(hass, mock_config_entry, mock_api_client)

    # Press prune button
    await hass.services.async_call(
        BUTTON_DOMAIN,
        "press",
        {"entity_id": "button.logshed_prune_database"},
        blocking=True,
    )
    mock_api_client.async_trigger_prune.assert_awaited_once()

    # Press vacuum button
    await hass.services.async_call(
        BUTTON_DOMAIN,
        "press",
        {"entity_id": "button.logshed_vacuum_database"},
        blocking=True,
    )
    mock_api_client.async_trigger_vacuum.assert_awaited_once()


async def test_prune_button_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test prune button conflict and cooldown error handling."""
    await _setup_enabled_buttons(hass, mock_config_entry, mock_api_client)

    # Conflict 409
    mock_api_client.async_trigger_prune = AsyncMock(
        side_effect=LogShedConflict("Operation in progress")
    )
    with pytest.raises(HomeAssistantError, match="already in progress"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            "press",
            {"entity_id": "button.logshed_prune_database"},
            blocking=True,
        )

    # Cooldown 429
    mock_api_client.async_trigger_prune = AsyncMock(
        side_effect=LogShedRateLimited("Cooldown active", retry_after=120)
    )
    with pytest.raises(HomeAssistantError, match="Prune cooldown active"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            "press",
            {"entity_id": "button.logshed_prune_database"},
            blocking=True,
        )


async def test_vacuum_button_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test vacuum button conflict, disk space, and cooldown error handling."""
    await _setup_enabled_buttons(hass, mock_config_entry, mock_api_client)

    # Conflict 409
    mock_api_client.async_trigger_vacuum = AsyncMock(
        side_effect=LogShedConflict("Operation in progress")
    )
    with pytest.raises(HomeAssistantError, match="already in progress"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            "press",
            {"entity_id": "button.logshed_vacuum_database"},
            blocking=True,
        )

    # Insufficient disk space 400
    mock_api_client.async_trigger_vacuum = AsyncMock(
        side_effect=LogShedBadRequest("Insufficient disk space")
    )
    with pytest.raises(HomeAssistantError, match="Insufficient disk space for VACUUM"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            "press",
            {"entity_id": "button.logshed_vacuum_database"},
            blocking=True,
        )

    # Cooldown 429
    mock_api_client.async_trigger_vacuum = AsyncMock(
        side_effect=LogShedRateLimited("Cooldown active", retry_after=60)
    )
    with pytest.raises(HomeAssistantError, match="Vacuum cooldown active"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            "press",
            {"entity_id": "button.logshed_vacuum_database"},
            blocking=True,
        )


async def test_buttons_report_operation_still_running(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test a timed-out prune or vacuum says the operation may still be running."""
    await _setup_enabled_buttons(hass, mock_config_entry, mock_api_client)

    mock_api_client.async_trigger_prune = AsyncMock(side_effect=LogShedOperationTimeout("slow"))
    mock_api_client.async_trigger_vacuum = AsyncMock(side_effect=LogShedOperationTimeout("slow"))
    for entity_id, label in (
        ("button.logshed_prune_database", "Prune"),
        ("button.logshed_vacuum_database", "Vacuum"),
    ):
        with pytest.raises(
            HomeAssistantError,
            match=f"{label} did not finish within 10 minutes and may still be running",
        ):
            await hass.services.async_call(
                BUTTON_DOMAIN, "press", {"entity_id": entity_id}, blocking=True
            )


async def test_buttons_not_created_without_system_write(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api_client: LogShedApiClient,
) -> None:
    """Test the prune and vacuum buttons need the system:write scope."""
    mock_api_client.async_verify_auth = AsyncMock(
        return_value=LogShedAuthInfo(
            valid=True,
            name="Read only",
            scopes=["system:read", "maintenance:write"],
            expires_at=None,
        )
    )
    await setup_integration(hass, mock_config_entry, mock_api_client, [Platform.BUTTON])

    assert hass.states.get("button.logshed_prune_database") is None
    assert hass.states.get("button.logshed_vacuum_database") is None
