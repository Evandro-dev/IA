from typing import Optional, Dict, Any


def create_image_generation_tool(
    *,
    action: Optional[str] = None,
    partial_images: Optional[int] = None,
    background: Optional[str] = None,
    input_fidelity: Optional[str] = None,
    moderation: Optional[str] = None,
    output_format: Optional[str] = None,
    output_compression: Optional[int] = None,
    quality: Optional[str] = None,
    size: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    tool: Dict[str, Any] = {"type": "image_generation"}

    optional_fields = {
        "action": action,
        "partial_images": partial_images,
        "background": background,
        "input_fidelity": input_fidelity,
        "moderation": moderation,
        "output_format": output_format,
        "output_compression": output_compression,
        "quality": quality,
        "size": size,
    }

    for key, value in optional_fields.items():
        if value is not None:
            tool[key] = value

    if extra:
        tool.update(dict(extra))

    return tool
