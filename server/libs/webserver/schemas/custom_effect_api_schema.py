from libs.custom_effects import ALL_PATTERNS, CATEGORIES
from libs.webserver.schemas.custom_types import valid_device_id_type, valid_group_id_type

_TARGET_SCHEMA = {
    "anyOf": [
        valid_device_id_type,
        valid_group_id_type,
        {"type": "string", "enum": ["all_devices"]},
    ]
}

VARIATION_SCHEMA = {
    "type": "object",
    "required": ["name", "category", "pattern", "colors"],
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 75},
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "description": {"type": "string", "maxLength": 500},
        "summary": {"type": "string", "maxLength": 200},
        "pattern": {"type": "string", "enum": list(ALL_PATTERNS)},
        "colors": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "anyOf": [
                    {
                        "type": "array",
                        "minItems": 3,
                        "maxItems": 3,
                        "items": {"type": "integer", "minimum": 0, "maximum": 255},
                    },
                    {"type": "string"},
                ]
            },
        },
        "speed": {"type": "number", "minimum": 1, "maximum": 100},
        "intensity": {"type": "number", "minimum": 0.1, "maximum": 1},
        "density": {"type": "number", "minimum": 0.05, "maximum": 1},
        "width": {"type": "integer", "minimum": 1, "maximum": 40},
        "reverse": {"type": "boolean"},
        "audio_reactive": {"type": "boolean"},
    },
}

GENERATE_VARIATIONS_SCHEMA = {
    "type": "object",
    "required": ["description", "category"],
    "additionalProperties": False,
    "properties": {
        "description": {"type": "string", "minLength": 1, "maxLength": 500},
        "category": {"type": "string", "enum": list(CATEGORIES)},
    },
}

DEMO_VARIATION_SCHEMA = {
    "type": "object",
    "required": ["device", "variation"],
    "additionalProperties": False,
    "properties": {
        "device": _TARGET_SCHEMA,
        "variation": VARIATION_SCHEMA,
    },
}

ADD_CUSTOM_EFFECT_SCHEMA = {
    "type": "object",
    "required": ["variation"],
    "additionalProperties": False,
    "properties": {
        "device": _TARGET_SCHEMA,
        "variation": VARIATION_SCHEMA,
    },
}

UPDATE_CUSTOM_EFFECT_SCHEMA = {
    "type": "object",
    "required": ["effect", "settings"],
    "additionalProperties": False,
    "properties": {
        "effect": {
            "type": "string",
            "pattern": r"^effect_custom_[a-f0-9]{8}$",
        },
        "settings": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 75},
                "colors": VARIATION_SCHEMA["properties"]["colors"],
                "speed": VARIATION_SCHEMA["properties"]["speed"],
                "intensity": VARIATION_SCHEMA["properties"]["intensity"],
                "density": VARIATION_SCHEMA["properties"]["density"],
                "width": VARIATION_SCHEMA["properties"]["width"],
                "reverse": VARIATION_SCHEMA["properties"]["reverse"],
            },
        },
    },
}

DELETE_CUSTOM_EFFECT_SCHEMA = {
    "type": "object",
    "required": ["effect"],
    "additionalProperties": False,
    "properties": {
        "effect": {
            "type": "string",
            "pattern": r"^effect_custom_[a-f0-9]{8}$",
        }
    },
}
