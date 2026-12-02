"""Helpers that build the JSON schema of a structured answer."""


def _nullable(kind):
    return {"type": [kind, "null"]}


def _object(**properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}
