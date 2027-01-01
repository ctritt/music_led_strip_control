from __future__ import annotations

from libs.audio_info import AudioInfo
from libs.custom_effects import custom_effects_by_category
from libs.effects_enum import EffectNames, EffectsEnum
from libs.webserver.executer_base import ExecuterBase


class GeneralExecuter(ExecuterBase):

    def get_colors(self) -> dict[str, str]:
        """Return colors."""
        return {key: key for key in self._config["colors"]}

    def get_gradients(self) -> dict[str, str]:
        """Return gradients."""
        return {key: key for key in self._config["gradients"]}

    def get_led_strips(self) -> dict[str, str]:
        """Return LED strips."""
        return dict(self._config["led_strips"])

    def get_logging_levels(self) -> dict[str, str]:
        """Return logging levels."""
        return dict(self._config["logging_levels"])

    def get_audio_devices(self) -> dict:
        """Return audio devices."""
        audio_devices = AudioInfo.get_audio_devices(self._py_audio)
        return {value.device_id: value.to_string() for value in audio_devices}

    @staticmethod
    def get_output_types() -> dict[str, str]:
        """Return output types."""
        return {
            "output_raspi": "Output Raspberry Pi",
            "output_udp": "Output Network via UDP"
        }

    def get_effects(self) -> dict[str, dict]:
        """Return effects."""
        self._config.setdefault("custom_effects", {})
        custom_effects = self._config["custom_effects"]
        non_music = {**EffectNames.non_music, **custom_effects_by_category(self._config, "non_music")}
        music = {**EffectNames.music, **custom_effects_by_category(self._config, "music")}
        special = {**EffectNames.special, **custom_effects_by_category(self._config, "special")}
        order = {effect.name: index for index, effect in enumerate(EffectsEnum, 1)}
        order.update({effect_id: index for index, effect_id in enumerate(custom_effects, len(order) + 1)})

        return {
            "non_music": non_music,
            "music": music,
            "special": special,
            "custom": {
                effect_id: {
                    "name": definition.get("name", effect_id),
                    "category": definition.get("category", "non_music"),
                }
                for effect_id, definition in custom_effects.items()
            },
            "order": order
        }
