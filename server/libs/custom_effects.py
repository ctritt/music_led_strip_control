from __future__ import annotations

import re
from copy import deepcopy
from secrets import token_hex

PREVIEW_EFFECT_ID = "effect_custom_preview"
CUSTOM_EFFECT_ID_PATTERN = re.compile(r"^effect_custom_[a-f0-9]{8}$")
MAX_CUSTOM_EFFECTS = 100

CATEGORIES = ("special", "non_music", "music")

NON_MUSIC_PATTERNS = (
    "gradient_scroll",
    "pulse",
    "chase",
    "twinkle",
    "wave",
    "strobe",
    "breathe",
    "comet",
)
MUSIC_PATTERNS = (
    "spectrum",
    "bass_pulse",
    "beat_flash",
    "vu_meter",
    "frequency_scroll",
    "energy_wave",
)
SPECIAL_PATTERNS = (
    "palette_cycle",
    "sparkle_burst",
    "dual_wave",
    "morph",
)
ALL_PATTERNS = (*NON_MUSIC_PATTERNS, *MUSIC_PATTERNS, *SPECIAL_PATTERNS)

PATTERNS_BY_CATEGORY = {
    "non_music": NON_MUSIC_PATTERNS,
    "music": MUSIC_PATTERNS,
    "special": SPECIAL_PATTERNS,
}

_CONTROL_META = {
    "speed": {"id": "speed", "label": "Speed", "type": "range", "min": 1, "max": 100, "step": 1},
    "intensity": {"id": "intensity", "label": "Intensity", "type": "range", "min": 0.1, "max": 1, "step": 0.05},
    "density": {"id": "density", "label": "Density", "type": "range", "min": 0.05, "max": 1, "step": 0.05},
    "width": {"id": "width", "label": "Length", "type": "range", "min": 1, "max": 40, "step": 1},
    "reverse": {"id": "reverse", "label": "Reverse", "type": "checkbox"},
    "colors": {"id": "colors", "label": "Colors", "type": "colors"},
}

_PATTERN_CONTROLS = {
    "gradient_scroll": ("speed", "intensity", "width", "reverse", "colors"),
    "pulse": ("speed", "intensity", "colors"),
    "chase": ("speed", "intensity", "width", "reverse", "colors"),
    "twinkle": ("speed", "intensity", "density", "colors"),
    "wave": ("speed", "intensity", "width", "reverse", "colors"),
    "strobe": ("speed", "intensity", "colors"),
    "breathe": ("speed", "intensity", "colors"),
    "comet": ("speed", "intensity", "width", "reverse", "colors"),
    "spectrum": ("intensity", "density", "colors"),
    "bass_pulse": ("speed", "intensity", "colors"),
    "beat_flash": ("speed", "intensity", "density", "colors"),
    "vu_meter": ("intensity", "width", "colors"),
    "frequency_scroll": ("speed", "intensity", "reverse", "colors"),
    "energy_wave": ("speed", "intensity", "width", "colors"),
    "palette_cycle": ("speed", "intensity", "colors"),
    "sparkle_burst": ("speed", "intensity", "density", "width", "colors"),
    "dual_wave": ("speed", "intensity", "width", "reverse", "colors"),
    "morph": ("speed", "intensity", "width", "colors"),
}

_PATTERN_LABELS = {
    "gradient_scroll": {"width": "Gradient Width"},
    "chase": {"width": "Tail Length"},
    "twinkle": {"density": "Sparkle Density"},
    "wave": {"width": "Wavelength"},
    "comet": {"width": "Tail Length"},
    "spectrum": {"density": "Sensitivity"},
    "beat_flash": {"density": "Decay"},
    "vu_meter": {"width": "Bar Length"},
    "energy_wave": {"width": "Wavelength"},
    "sparkle_burst": {"density": "Sparkle Density", "width": "Burst Length"},
    "dual_wave": {"width": "Wavelength"},
    "morph": {"width": "Blend Width"},
}

_KEYWORD_COLORS = {
    "ocean": [[0, 70, 160], [0, 170, 210], [170, 230, 255]],
    "sea": [[0, 70, 160], [0, 170, 210], [170, 230, 255]],
    "water": [[0, 90, 180], [0, 180, 220], [200, 240, 255]],
    "fire": [[255, 30, 0], [255, 110, 0], [255, 200, 40]],
    "flame": [[255, 30, 0], [255, 110, 0], [255, 200, 40]],
    "sunset": [[255, 80, 40], [255, 140, 60], [120, 40, 140]],
    "forest": [[10, 80, 20], [40, 160, 50], [160, 220, 80]],
    "jungle": [[10, 80, 20], [40, 160, 50], [160, 220, 80]],
    "aurora": [[20, 220, 140], [40, 120, 255], [180, 60, 255]],
    "party": [[255, 0, 120], [0, 220, 255], [255, 220, 0]],
    "rainbow": [[255, 0, 0], [255, 160, 0], [0, 220, 80], [0, 120, 255], [160, 0, 255]],
    "ice": [[180, 230, 255], [80, 160, 255], [230, 250, 255]],
    "snow": [[180, 230, 255], [80, 160, 255], [230, 250, 255]],
    "love": [[255, 40, 90], [255, 120, 160], [180, 0, 60]],
    "halloween": [[255, 90, 0], [120, 0, 180], [20, 20, 20]],
    "christmas": [[200, 0, 20], [0, 140, 40], [240, 240, 240]],
    "gold": [[255, 180, 40], [255, 220, 120], [180, 110, 20]],
    "night": [[10, 10, 40], [40, 40, 120], [120, 80, 200]],
}

_KEYWORD_PATTERNS = {
    "twinkle": "twinkle",
    "sparkle": "sparkle_burst",
    "pulse": "pulse",
    "breathe": "breathe",
    "breath": "breathe",
    "chase": "chase",
    "comet": "comet",
    "wave": "wave",
    "strobe": "strobe",
    "flash": "strobe",
    "scroll": "gradient_scroll",
    "rainbow": "gradient_scroll",
    "spectrum": "spectrum",
    "vu": "vu_meter",
    "beat": "beat_flash",
    "bass": "bass_pulse",
    "energy": "energy_wave",
}


def is_preview_effect(effect_id: str) -> bool:
    """Return True when the effect id is the temporary demo slot."""
    return effect_id == PREVIEW_EFFECT_ID


def is_saved_custom_effect(effect_id: str) -> bool:
    """Return True when the effect id belongs to a saved custom effect."""
    return bool(CUSTOM_EFFECT_ID_PATTERN.fullmatch(effect_id))


def is_runtime_custom_effect(effect_id: str) -> bool:
    """Return True when the effect is rendered by the custom effect engine."""
    return is_preview_effect(effect_id) or is_saved_custom_effect(effect_id)


def new_custom_effect_id(existing_ids: set[str] | dict) -> str:
    """Return an unused custom effect id."""
    for _ in range(1000):
        effect_id = f"effect_custom_{token_hex(4)}"
        if effect_id not in existing_ids:
            return effect_id
    raise RuntimeError("Could not allocate a custom effect id.")


def patterns_for_category(category: str) -> tuple[str, ...]:
    """Return the allowed renderer patterns for a category."""
    return PATTERNS_BY_CATEGORY.get(category, NON_MUSIC_PATTERNS)


def controls_for_pattern(pattern: str) -> list[dict]:
    """Return the editable controls that apply to a custom effect pattern."""
    control_ids = _PATTERN_CONTROLS.get(pattern, ("speed", "intensity", "colors"))
    labels = _PATTERN_LABELS.get(pattern, {})
    controls = []
    for control_id in control_ids:
        control = dict(_CONTROL_META[control_id])
        if control_id in labels:
            control["label"] = labels[control_id]
        controls.append(control)
    return controls


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp a numeric value to an inclusive range."""
    return max(minimum, min(maximum, value))


def sanitize_color(color) -> list[int] | None:
    """Return an RGB triple when the value can be interpreted as a color."""
    if isinstance(color, str):
        hex_color = color.strip().lstrip("#")
        if len(hex_color) == 6 and all(char in "0123456789abcdefABCDEF" for char in hex_color):
            return [int(hex_color[index:index + 2], 16) for index in (0, 2, 4)]
        return None

    if not isinstance(color, (list, tuple)) or len(color) < 3:
        return None

    try:
        rgb = [int(clamp(float(channel), 0, 255)) for channel in color[:3]]
    except (TypeError, ValueError):
        return None
    return rgb


def sanitize_name(name: str, fallback: str) -> str:
    """Return a config-safe effect name."""
    cleaned = re.sub(r"[^a-zA-Z0-9_ ()-]+", " ", str(name or "")).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        cleaned = fallback
    return cleaned[:75]


def sanitize_definition(raw: dict, category: str, description: str, fallback_name: str) -> dict | None:
    """Normalize a generated variation into a stored custom effect definition."""
    if not isinstance(raw, dict):
        return None

    allowed_patterns = patterns_for_category(category)
    pattern = str(raw.get("pattern", "")).strip().lower().replace(" ", "_").replace("-", "_")
    if pattern not in allowed_patterns:
        pattern = allowed_patterns[0]

    colors = []
    for color in raw.get("colors", []):
        sanitized = sanitize_color(color)
        if sanitized is not None:
            colors.append(sanitized)
        if len(colors) == 6:
            break
    if not colors:
        colors = [[0, 120, 255], [0, 220, 180], [180, 80, 255]]

    try:
        speed = float(raw.get("speed", 40))
    except (TypeError, ValueError):
        speed = 40
    try:
        intensity = float(raw.get("intensity", 0.8))
    except (TypeError, ValueError):
        intensity = 0.8
    try:
        density = float(raw.get("density", 0.35))
    except (TypeError, ValueError):
        density = 0.35
    try:
        width = int(raw.get("width", 6))
    except (TypeError, ValueError):
        width = 6

    reverse = raw.get("reverse", False)
    if isinstance(reverse, str):
        reverse = reverse.strip().lower() in {"1", "true", "yes", "on"}

    audio_reactive = category == "music" or bool(raw.get("audio_reactive", False))
    if category != "music":
        audio_reactive = False

    name = sanitize_name(raw.get("name", ""), fallback_name)
    summary = str(raw.get("summary") or raw.get("description") or name).strip()[:200]
    if not summary:
        summary = name

    return {
        "name": name,
        "category": category,
        "description": str(description).strip()[:500],
        "summary": summary,
        "pattern": pattern,
        "colors": colors,
        "speed": clamp(speed, 1, 100),
        "intensity": clamp(intensity, 0.1, 1),
        "density": clamp(density, 0.05, 1),
        "width": int(clamp(width, 1, 40)),
        "reverse": bool(reverse),
        "audio_reactive": audio_reactive,
    }


def custom_effects_by_category(config: dict, category: str) -> dict[str, str]:
    """Return saved custom effect names for one category."""
    effects = {}
    for effect_id, definition in config.get("custom_effects", {}).items():
        if definition.get("category") == category:
            effects[effect_id] = definition.get("name", effect_id)
    return effects


def known_effect_ids(config: dict, include_preview: bool = True) -> set[str]:
    """Return built-in, special, and saved custom effect ids."""
    from libs.effects_enum import EffectNames  # noqa: PLC0415

    effect_ids = {
        *EffectNames.non_music,
        *EffectNames.music,
        *EffectNames.special,
        *config.get("custom_effects", {}),
    }
    if include_preview:
        effect_ids.add(PREVIEW_EFFECT_ID)
    return effect_ids


def get_effect_definition(config: dict, effect_id: str) -> dict | None:
    """Return the runtime definition for a preview or saved custom effect."""
    if is_preview_effect(effect_id):
        preview = config.get("custom_effect_preview")
        return deepcopy(preview) if isinstance(preview, dict) else None
    if is_saved_custom_effect(effect_id):
        definition = config.get("custom_effects", {}).get(effect_id)
        return deepcopy(definition) if isinstance(definition, dict) else None
    return None


def _colors_from_description(description: str) -> list[list[int]]:
    """Pick a palette from keywords in the user description."""
    lowered = description.lower()
    for keyword, colors in _KEYWORD_COLORS.items():
        if keyword in lowered:
            return deepcopy(colors)
    return [[0, 140, 255], [40, 220, 180], [180, 70, 255]]


def _preferred_pattern(description: str, category: str) -> str | None:
    """Return a pattern hinted by the description when it fits the category."""
    lowered = description.lower()
    allowed = patterns_for_category(category)
    for keyword, pattern in _KEYWORD_PATTERNS.items():
        if keyword in lowered and pattern in allowed:
            return pattern
    return None


def generate_local_variations(description: str, category: str) -> list[dict]:
    """Create three distinct variations from the description when local AI output is unusable."""
    allowed = list(patterns_for_category(category))
    preferred = _preferred_pattern(description, category)
    if preferred in allowed:
        allowed.remove(preferred)
        patterns = [preferred, *allowed[:2]]
    else:
        patterns = allowed[:3]

    while len(patterns) < 3:
        patterns.append(allowed[len(patterns) % len(allowed)])

    base_colors = _colors_from_description(description)
    adjectives = ("Soft", "Vivid", "Wide")
    speeds = (28, 52, 76)
    intensities = (0.55, 0.8, 1.0)
    densities = (0.2, 0.4, 0.65)
    widths = (4, 8, 14)
    variations = []

    for index, pattern in enumerate(patterns[:3]):
        colors = base_colors[index:] + base_colors[:index]
        name = sanitize_name(f"{adjectives[index]} {pattern.replace('_', ' ').title()}", f"Variation {index + 1}")
        variations.append(
            sanitize_definition(
                {
                    "name": name,
                    "summary": f"{adjectives[index]} {pattern.replace('_', ' ')} based on: {description.strip()[:80]}",
                    "pattern": pattern,
                    "colors": colors,
                    "speed": speeds[index],
                    "intensity": intensities[index],
                    "density": densities[index],
                    "width": widths[index],
                    "reverse": index == 2,
                    "audio_reactive": category == "music",
                },
                category,
                description,
                f"Variation {index + 1}",
            )
        )

    return variations
