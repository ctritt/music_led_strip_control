from flask import Blueprint, jsonify, request
from flask_login import login_required
from flask_openapi import swag_from
from libs.webserver.executer import Executer
from libs.webserver.executer_base import validate_schema
from libs.webserver.messages import (
    BadRequest,
    CustomEffectLimitReached,
    DeviceNotFound,
    EffectNotFound,
    UnprocessableEntity,
)
from libs.webserver.schemas.custom_effect_api_schema import (
    ADD_CUSTOM_EFFECT_SCHEMA,
    DELETE_CUSTOM_EFFECT_SCHEMA,
    DEMO_VARIATION_SCHEMA,
    GENERATE_VARIATIONS_SCHEMA,
    UPDATE_CUSTOM_EFFECT_SCHEMA,
)

custom_effect_api = Blueprint("custom_effect_api", __name__)


@custom_effect_api.get("/api/effects/custom")
@login_required
@swag_from("docs/custom_effect_api/get_custom_effects.yml")
def get_custom_effects():
    """Return all saved custom effects."""
    return jsonify(Executer.instance.custom_effect_executer.get_custom_effects())


@custom_effect_api.get("/api/effects/custom/<effect_id>")
@login_required
@swag_from("docs/custom_effect_api/get_custom_effect.yml")
def get_custom_effect(effect_id: str):
    """Return one saved custom effect."""
    data_out = Executer.instance.custom_effect_executer.get_custom_effect(effect_id)
    if data_out is EffectNotFound:
        return EffectNotFound.as_response()
    return jsonify(data_out)


@custom_effect_api.post("/api/effects/custom/generate")
@login_required
@swag_from("docs/custom_effect_api/generate_variations.yml")
def generate_variations():
    """Generate three effect variations from a description and category."""
    data_in = request.get_json()
    if not validate_schema(data_in, GENERATE_VARIATIONS_SCHEMA):
        return UnprocessableEntity.as_response()

    data_out = Executer.instance.custom_effect_executer.generate_variations(
        data_in["description"],
        data_in["category"],
    )
    if data_out is BadRequest:
        return BadRequest.as_response()
    return jsonify(data_out)


@custom_effect_api.post("/api/effects/custom/demo")
@login_required
@swag_from("docs/custom_effect_api/demo_variation.yml")
def demo_variation():
    """Demo a generated variation on the selected device or group."""
    data_in = request.get_json()
    if not validate_schema(data_in, DEMO_VARIATION_SCHEMA):
        return UnprocessableEntity.as_response()

    data_out = Executer.instance.custom_effect_executer.demo_variation(
        data_in["device"],
        data_in["variation"],
    )
    if data_out is DeviceNotFound:
        return DeviceNotFound.as_response()
    if data_out is BadRequest:
        return BadRequest.as_response()
    return jsonify(data_out)


@custom_effect_api.post("/api/effects/custom")
@login_required
@swag_from("docs/custom_effect_api/add_custom_effect.yml")
def add_custom_effect():
    """Save a generated variation as a new effect."""
    data_in = request.get_json()
    if not validate_schema(data_in, ADD_CUSTOM_EFFECT_SCHEMA):
        return UnprocessableEntity.as_response()

    data_out = Executer.instance.custom_effect_executer.add_custom_effect(
        data_in["variation"],
        data_in.get("device"),
    )
    if data_out is CustomEffectLimitReached:
        return CustomEffectLimitReached.as_response()
    if data_out is DeviceNotFound:
        return DeviceNotFound.as_response()
    if data_out is BadRequest:
        return BadRequest.as_response()
    return jsonify(data_out)


@custom_effect_api.put("/api/effects/custom")
@login_required
@swag_from("docs/custom_effect_api/update_custom_effect.yml")
def update_custom_effect():
    """Update the editable parameters of a saved custom effect."""
    data_in = request.get_json()
    if not validate_schema(data_in, UPDATE_CUSTOM_EFFECT_SCHEMA):
        return UnprocessableEntity.as_response()

    data_out = Executer.instance.custom_effect_executer.update_custom_effect(
        data_in["effect"],
        data_in["settings"],
    )
    if data_out is EffectNotFound:
        return EffectNotFound.as_response()
    if data_out is BadRequest:
        return BadRequest.as_response()
    return jsonify(data_out)


@custom_effect_api.delete("/api/effects/custom")
@login_required
@swag_from("docs/custom_effect_api/delete_custom_effect.yml")
def delete_custom_effect():
    """Delete a saved custom effect."""
    data_in = request.get_json()
    if not validate_schema(data_in, DELETE_CUSTOM_EFFECT_SCHEMA):
        return UnprocessableEntity.as_response()

    data_out = Executer.instance.custom_effect_executer.delete_custom_effect(data_in["effect"])
    if data_out is EffectNotFound:
        return EffectNotFound.as_response()
    return jsonify(data_out)
