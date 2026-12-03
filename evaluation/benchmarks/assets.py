import re
import unicodedata
from collections.abc import Callable, Mapping
from typing import Any

TextSkill = Callable[[str], str]

_NOT_WORD = re.compile(r"[^\w]+|_+")
_SEPARATORS = re.compile(r"[\W_]+")


def slugify_v1(text: str) -> str:
    return text.strip().lower().replace(" ", "-")


def slugify_v2(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text)
    kept = "".join(char for char in folded if not unicodedata.combining(char))
    return _NOT_WORD.sub("-", kept.lower()).strip("-")


def slugify_v3(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text)
    kept = "".join(char for char in folded if not unicodedata.combining(char))
    return _SEPARATORS.sub("-", kept.lower()).strip("-")


BUILTIN: Mapping[str, TextSkill] = {
    "text.slugify@0.1.0": slugify_v1,
    "text.slugify@0.2.0": slugify_v2,
    "text.slugify@0.3.0": slugify_v3,
}


class AssetError(Exception):
    pass


def resolve(assets: list[Any]) -> tuple[str, TextSkill]:
    for asset in assets:
        if isinstance(asset, dict) and asset.get("kind") == "builtin":
            entry = asset.get("entry")
            if isinstance(entry, str) and entry in BUILTIN:
                return entry, BUILTIN[entry]
    raise AssetError("version has no runnable built-in asset; the sandbox runtime is not built yet")
