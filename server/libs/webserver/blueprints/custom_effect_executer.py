from __future__ import annotations

from copy import deepcopy

from libs.custom_effects import (
    MAX_CUSTOM_EFFECTS,
    PREVIEW_EFFECT_ID,
    controls_for_pattern,
    is_saved_custom_effect,
    known_effect_ids,
    new_custom_effect_id,
    sanitize_definition,
)
from libs.local_ai_service import LocalAIService
from libs.webserver.executer_base import ExecuterBase
from libs.webserver.messages import BadRequest, CustomEffectLimitReached, DeviceNotFound, EffectNotFound


class CustomEffectExecuter(ExecuterBase):
    def __init__(self, config_lock, notification_queue_in, notification_queue_out, effects_queue, py_audio) -> None:
        super().__init__(config_lock, notification_queue_in, notification_queue_out, effects_queue, py_audio)
        self._local_ai = LocalAIService()
        self._ensure_custom_effect_config()

    def _ensure_custom_effect_config(self) -> None:
        """Add missing custom effect containers to the loaded config."""
        self._config.setdefault("custom_effects", {})
        self._config.setdefault("custom_effect_preview", None)

    def generate_variations(self, description: str, category: str) -> dict | BadRequest:
        """Generate three effect variations from a description and category."""
        description = description.strip()
        if not description or category not in {"special", "non_music", "music"}:
            return BadRequest
        return self._local_ai.generate_variations(description, category)

    def get_custom_effects(self) -> dict:
        """Return all saved custom effects."""
        self._ensure_custom_effect_config()
        return {"custom_effects": deepcopy(self._config["custom_effects"])}

    def get_custom_effect(self, effect_id: str) -> dict | EffectNotFound:
        """Return one saved custom effect."""
        self._ensure_custom_effect_config()
        definition = self._config["custom_effects"].get(effect_id)
        if definition is None:
            return EffectNotFound
        payload = deepcopy(definition)
        return {
            "effect": effect_id,
            **payload,
            "controls": controls_for_pattern(payload.get("pattern", "")),
        }

    def demo_variation(self, device: str, variation: dict) -> dict | DeviceNotFound | BadRequest:
        """Apply a generated variation to the selected device, group, or all devices."""
        devices = self._devices_for_target(device)
        if devices is DeviceNotFound:
            return DeviceNotFound

        category = variation.get("category")
        description = variation.get("description", "")
        definition = sanitize_definition(variation, category, description, "Preview Effect")
        if definition is None:
            return BadRequest

        self._ensure_custom_effect_config()
        self._config["custom_effect_preview"] = definition
        for device_id in devices:
            self._config["device_configs"][device_id]["effects"]["last_effect"] = PREVIEW_EFFECT_ID
            self.control_cycle_job_safe(device_id)

        self.save_config()
        self.refresh_device(self.all_devices_id if device == self.all_devices_id or device.startswith("group_") else device)
        return {"device": device, "effect": PREVIEW_EFFECT_ID, "preview": definition}

    def add_custom_effect(self, variation: dict, device: str | None = None) -> dict | BadRequest | CustomEffectLimitReached | DeviceNotFound:
        """Save a generated variation as a new effect and optionally activate it."""
        self._ensure_custom_effect_config()
        if len(self._config["custom_effects"]) >= MAX_CUSTOM_EFFECTS:
            return CustomEffectLimitReached

        category = variation.get("category")
        description = variation.get("description", "")
        definition = sanitize_definition(variation, category, description, "Custom Effect")
        if definition is None or category not in {"special", "non_music", "music"}:
            return BadRequest

        effect_id = new_custom_effect_id(self._config["custom_effects"])
        self._config["custom_effects"][effect_id] = definition

        activated_device = None
        if device:
            devices = self._devices_for_target(device)
            if devices is DeviceNotFound:
                return DeviceNotFound
            for device_id in devices:
                self._config["device_configs"][device_id]["effects"]["last_effect"] = effect_id
                self.control_cycle_job_safe(device_id)
            activated_device = device

        self.save_config()
        self.refresh_device(self.all_devices_id)
        return {
            "effect": effect_id,
            "device": activated_device,
            **definition,
        }

    def update_custom_effect(self, effect_id: str, settings: dict) -> dict | EffectNotFound | BadRequest:
        """Update the editable parameters of a saved custom effect."""
        self._ensure_custom_effect_config()
        existing = self._config["custom_effects"].get(effect_id)
        if existing is None:
            return EffectNotFound

        merged = {
            **existing,
            **settings,
            "pattern": existing["pattern"],
            "category": existing["category"],
            "description": existing.get("description", ""),
        }
        definition = sanitize_definition(
            merged,
            existing["category"],
            existing.get("description", ""),
            existing.get("name", "Custom Effect"),
        )
        if definition is None:
            return BadRequest

        self._config["custom_effects"][effect_id] = definition
        self.save_config()
        self.refresh_device(self.all_devices_id)
        return {
            "effect": effect_id,
            **definition,
            "controls": controls_for_pattern(definition["pattern"]),
        }

    def delete_custom_effect(self, effect_id: str) -> dict | EffectNotFound:
        """Delete a saved custom effect and turn off devices that were using it."""
        self._ensure_custom_effect_config()
        if effect_id not in self._config["custom_effects"]:
            return EffectNotFound

        self._config["custom_effects"].pop(effect_id)
        for device_config in self._config["device_configs"].values():
            if device_config["effects"]["last_effect"] == effect_id:
                device_config["effects"]["last_effect"] = "effect_off"

        schedules = self._config["general_settings"].get("schedules", {})
        for schedule in schedules.values():
            if schedule.get("on_effect") == effect_id:
                schedule["on_effect"] = "effect_fade"

        self.save_config()
        self.refresh_device(self.all_devices_id)
        return {"effect": effect_id, "deleted": True}

    def is_known_effect(self, effect_id: str) -> bool:
        """Return True when an effect id can be activated."""
        self._ensure_custom_effect_config()
        return effect_id in known_effect_ids(self._config)

    def control_cycle_job_safe(self, device_id: str) -> None:
        """Pause Random Cycle when a custom or preview effect is activated."""
        job = self.scheduler.get_job(device_id)
        if job:
            self.scheduler.pause_job(device_id)

    def is_custom_or_preview(self, effect_id: str) -> bool:
        """Return True when the effect id is a saved custom effect or the preview slot."""
        return effect_id == PREVIEW_EFFECT_ID or is_saved_custom_effect(effect_id)
