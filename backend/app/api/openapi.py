"""Keep published component IDs stable when Pydantic disambiguates class names."""

from fastapi import FastAPI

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
            for current, public in _COMPONENT_IDS.items():
                if current in models:
                    models[public] = models.pop(current)
            _references(schema)
        return self.openapi_schema
