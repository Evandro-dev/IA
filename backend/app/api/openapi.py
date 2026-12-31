"""Keep published component IDs stable when Pydantic disambiguates class names."""

from fastapi import FastAPI

from app.schemas.common import Problem

_COMPONENT_IDS = {
    "app__schemas__identity__deletion__Confirm": "app__api__deletion__Confirm",
    "app__schemas__identity__email__Confirm": "app__api__email__Confirm",
    "app__schemas__identity__identities__Completion": "app__api__identities__Completion",
    "app__schemas__identity__enrollment__Completion": "app__services__identity__enrollment__Completion",
}


def _references(node):
    if isinstance(node, list):
        for child in node:
            _references(child)
    elif isinstance(node, dict):
        prefix = "#/components/schemas/"
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith(prefix):
            name = ref[len(prefix) :]
            if name in _COMPONENT_IDS:
                node["$ref"] = prefix + _COMPONENT_IDS[name]
        for value in node.values():
            _references(value)


class OrionAPI(FastAPI):
    def openapi(self):
        if self.openapi_schema is None:
            schema = super().openapi()
            models = schema["components"]["schemas"]
            # RequestValidationError is handled centrally by core.exceptions.
            # Only replace FastAPI's implicit response, preserving explicit route contracts.
            for path in schema["paths"].values():
                for operation in path.values():
                    if not isinstance(operation, dict):
                        continue
                    response = operation.get("responses", {}).get("422", {})
                    media = response.get("content", {}).get("application/json", {})
                    if media.get("schema") == {"$ref": "#/components/schemas/HTTPValidationError"}:
                        media["schema"] = {"$ref": "#/components/schemas/Problem"}
            models["Problem"] = Problem.model_json_schema()
            models.pop("HTTPValidationError", None)
            models.pop("ValidationError", None)
            for current, public in _COMPONENT_IDS.items():
                if current in models:
                    models[public] = models.pop(current)
            _references(schema)
        return self.openapi_schema
