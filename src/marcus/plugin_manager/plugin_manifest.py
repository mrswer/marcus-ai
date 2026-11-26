from base64 import b64encode
from pathlib import Path
from typing import List

from pydantic import BaseModel, field_validator

# Plugins without a thumbnail of their own show the Marcus mark.
_LOGO = Path(__file__).parent.parent / "assets" / "logo.svg"
# Plugin cards are landscape and crop to fill, so the square mark gets side room.
_THUMB = _LOGO.read_bytes().replace(b'viewBox="0 0 200 200"', b'viewBox="-83.5 -25 367 250"')
DEFAULT_THUMB = "data:image/svg+xml;base64," + b64encode(_THUMB).decode()


class PluginManifest(BaseModel):
    name: str
    version: str = "0.0.0"
    thumb: str = DEFAULT_THUMB
    tags: List[str] = []
    description: str = (
        "Description not found for this plugin."
        "Please create a plugin.json manifest"
        " in the plugin folder."
    )
    author_name: str = "Unknown"
    author_url: str = "Unknown"
    plugin_url: str = "Unknown"
    min_marcus_version: str = "Unknown"
    max_marcus_version: str = ""

    @field_validator("tags", mode="before")
    def split_comma_string(cls, v):
        """Accept a list, or a comma-separated string.

        Manifests declare `"tags": ["a", "b"]`, but `"a, b"` is parsed too
        rather than rejecting the plugin.
        """
        if isinstance(v, str):
            return [t.strip() for t in v.split(",") if t.strip()]
        return v
