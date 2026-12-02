"""Load prompt profiles. A typo key falls back to the default profile."""

from pathlib import Path

import yaml

from app.core.logging import get_logger
from app.llm.prompts.contracts import Profile

log = get_logger(__name__)

_DIR = Path(__file__).with_name("profiles")
_KNOWN = set(Profile.model_fields)


def load_profile(name: str) -> Profile:
    path = _DIR / f"{name}.yaml"
    if not path.is_file():
        log.warning("prompt_profile_missing", module="llm.prompts", profile=name)
        if name != "default":
            return load_profile("default")
        return Profile(name="default", version="1")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raw = {}
    unknown = sorted(key for key in raw if key not in _KNOWN)
    if unknown:
        log.warning(
            "prompt_profile_unknown_key",
            module="llm.prompts",
            profile=name,
            keys=",".join(unknown),
        )
        if name != "default":
            return load_profile("default")
    raw["name"] = str(raw.get("name") or name)
    raw["version"] = str(raw.get("version") or "1")
    return Profile.model_validate({key: value for key, value in raw.items() if key in _KNOWN})
