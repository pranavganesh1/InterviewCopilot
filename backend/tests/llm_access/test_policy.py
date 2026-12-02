"""Policy matrix: spec section 1.1 plus review focus 3-5."""

import ast
from pathlib import Path
from uuid import uuid4

from app.llm_access import (
    AccessProfile,
    KeyMaterial,
    OrderEntry,
    ResolvedEntry,
    decide_access,
    select_entries,
)

UID = uuid4()


def _order(*providers: str, enabled: bool = True) -> list[OrderEntry]:
    return [OrderEntry(provider=p, model=f"{p}-model", enabled=enabled) for p in providers]


def _keys(*providers: str) -> dict[str, KeyMaterial]:
    return {p: KeyMaterial(api_key=f"{p}-key") for p in providers}


def _select(
    profile=None,
    *,
    purpose="default",
    user_order=(),
    admin_order=(),
    user_keys=None,
    admin_keys=None,
    free=True,
):
    return select_entries(
        profile or AccessProfile(user_id=UID),
        purpose=purpose,
        user_order=list(user_order),
        admin_order=list(admin_order),
        user_keys=user_keys or {},
        admin_keys=admin_keys or {},
        free_onboarding=free,
    )


def _pairs(entries: list[ResolvedEntry]) -> list[tuple[str, str]]:
    return [(e.provider, e.source) for e in entries]


def test_unpaid_uses_only_own_keys():
    out = _select(
        user_order=_order("gemini", "groq"),
        admin_order=_order("groq"),
        user_keys=_keys("gemini"),
        admin_keys=_keys("groq", "gemini"),
    )
    assert _pairs(out) == [("gemini", "user")]
    assert out[0].litellm_model == "gemini/gemini-model"
    assert out[0].api_key == "gemini-key"


def test_unpaid_without_keys_is_empty():
    assert (
        _select(
            user_order=_order("gemini"), admin_order=_order("gemini"), admin_keys=_keys("gemini")
        )
        == []
    )


def test_unpaid_with_own_key_and_no_order_uses_admin_order_shape_with_own_key():
    out = _select(
        admin_order=_order("gemini", "groq"),
        user_keys=_keys("gemini"),
        admin_keys=_keys("gemini", "groq"),
    )
    assert _pairs(out) == [("gemini", "user")]  # never the admin key for unpaid default calls


def test_paid_without_order_uses_admin_order():
    out = _select(
        AccessProfile(user_id=UID, is_paid=True),
        admin_order=_order("gemini", "groq"),
        admin_keys=_keys("gemini", "groq"),
    )
    assert _pairs(out) == [("gemini", "admin"), ("groq", "admin")]


def test_paid_own_key_wins_admin_fills_gaps():
    out = _select(
        AccessProfile(user_id=UID, is_paid=True),
        user_order=_order("gemini", "groq"),
        admin_order=_order("nim"),
        user_keys=_keys("gemini"),
        admin_keys=_keys("groq", "gemini"),
    )
    assert _pairs(out) == [("gemini", "user"), ("groq", "admin")]


def test_admin_superuser_like_paid():
    out = _select(
        AccessProfile(user_id=UID, is_admin=True, onboarding_access="blocked"),
        admin_order=_order("gemini"),
        admin_keys=_keys("gemini"),
        free=False,
    )
    assert _pairs(out) == [("gemini", "admin")]


def test_system_call_uses_admin():
    out = _select(
        AccessProfile(user_id=None),
        user_order=_order("groq"),
        admin_order=_order("gemini"),
        user_keys=_keys("groq"),
        admin_keys=_keys("gemini", "groq"),
    )
    assert _pairs(out) == [("gemini", "admin")]


def test_free_onboarding_uses_admin_for_unpaid():
    out = _select(purpose="onboarding", admin_order=_order("gemini"), admin_keys=_keys("gemini"))
    assert _pairs(out) == [("gemini", "admin")]


def test_free_onboarding_off_blocks_unpaid():
    assert (
        _select(
            purpose="onboarding",
            admin_order=_order("gemini"),
            admin_keys=_keys("gemini"),
            free=False,
        )
        == []
    )


def test_onboarding_allowed_overrides_global_off():
    out = _select(
        AccessProfile(user_id=UID, onboarding_access="allowed"),
        purpose="onboarding",
        admin_order=_order("gemini"),
        admin_keys=_keys("gemini"),
        free=False,
    )
    assert _pairs(out) == [("gemini", "admin")]


def test_blocked_onboarding_does_not_get_admin_keys():
    out = _select(
        AccessProfile(user_id=UID, onboarding_access="blocked"),
        purpose="onboarding",
        admin_order=_order("gemini"),
        admin_keys=_keys("gemini"),
    )
    assert out == []


def test_blocked_and_unblocked_resolve_alike_for_own_key_without_order():
    """Own keys are always usable: blocking only removes the admin-key fallback."""
    results = []
    for access in ("default", "blocked"):
        results.append(
            _pairs(
                _select(
                    AccessProfile(user_id=UID, onboarding_access=access),
                    purpose="onboarding",
                    admin_order=_order("gemini"),
                    user_keys=_keys("gemini"),
                    admin_keys=_keys("gemini"),
                )
            )
        )
    assert results == [[("gemini", "user")], [("gemini", "user")]]


def test_blocked_onboarding_still_uses_own_key():
    out = _select(
        AccessProfile(user_id=UID, onboarding_access="blocked"),
        purpose="onboarding",
        user_order=_order("groq"),
        admin_order=_order("gemini"),
        user_keys=_keys("groq"),
        admin_keys=_keys("gemini"),
    )
    assert _pairs(out) == [("groq", "user")]


def test_onboarding_falls_back_to_admin_order_when_own_order_unusable():
    out = _select(
        purpose="onboarding",
        user_order=_order("groq"),
        admin_order=_order("gemini"),
        admin_keys=_keys("gemini"),
    )
    assert _pairs(out) == [("gemini", "admin")]


def test_onboarding_does_not_cover_default_or_background_purpose():
    for purpose in ("default", "background"):
        assert (
            _select(purpose=purpose, admin_order=_order("gemini"), admin_keys=_keys("gemini")) == []
        )


def test_entry_without_key_skipped():
    out = _select(
        user_order=_order("gemini", "groq"),
        user_keys={"gemini": KeyMaterial(api_key=None), "groq": KeyMaterial(api_key="k")},
    )
    assert _pairs(out) == [("groq", "user")]


def test_local_entry_needs_base_url_not_key():
    admin = AccessProfile(user_id=UID, is_admin=True)  # only admins may point at a URL
    material = KeyMaterial(api_key=None, base_url="http://h:11434/v1")
    out = _select(
        admin,
        user_order=[OrderEntry(provider="local", model="llama3.1:8b")],
        user_keys={"local": material},
    )
    assert len(out) == 1
    assert out[0].litellm_model == "openai/llama3.1:8b"
    assert out[0].api_base == "http://h:11434/v1"
    assert out[0].api_key is None
    # No base URL -> unusable, even with a key.
    assert (
        _select(
            admin,
            user_order=[OrderEntry(provider="local", model="m")],
            user_keys={"local": KeyMaterial(api_key="k", base_url=None)},
        )
        == []
    )


def test_api_base_only_set_for_local():
    out = _select(
        user_order=_order("groq"),
        user_keys={"groq": KeyMaterial(api_key="k", base_url="http://ignored")},
    )
    assert out[0].api_base is None


def test_nim_route():
    out = _select(user_order=[OrderEntry(provider="nim", model="nvidia/x")], user_keys=_keys("nim"))
    assert out[0].litellm_model == "nim/nvidia/x"


def test_disabled_entries_skipped():
    assert _select(user_order=_order("gemini", enabled=False), user_keys=_keys("gemini")) == []


def test_duplicate_entries_collapsed():
    order = _order("gemini") + _order("gemini")
    assert len(_select(user_order=order, user_keys=_keys("gemini"))) == 1


def test_resolved_entry_repr_redacts_key():
    out = _select(user_order=_order("gemini"), user_keys=_keys("gemini"))
    assert "gemini-key" not in repr(out[0])
    assert "gemini-key" not in repr(KeyMaterial(api_key="gemini-key"))


def test_decide_access_matrix():
    def d(**kw):
        return decide_access(AccessProfile(user_id=UID, **kw), free_onboarding=True)

    assert d().may_use_admin_keys is False and d().onboarding_uses_admin_keys is True
    assert d(is_paid=True).may_use_admin_keys is True
    assert d(is_admin=True).may_use_admin_keys is True
    assert d(onboarding_access="blocked").onboarding_uses_admin_keys is False
    off = decide_access(AccessProfile(user_id=UID), free_onboarding=False)
    assert off.onboarding_uses_admin_keys is False
    allowed = decide_access(
        AccessProfile(user_id=UID, onboarding_access="allowed"), free_onboarding=False
    )
    assert allowed.onboarding_uses_admin_keys is True
    admin = decide_access(
        AccessProfile(user_id=UID, is_admin=True, onboarding_access="blocked"),
        free_onboarding=False,
    )
    assert admin.onboarding_uses_admin_keys is True


def test_policy_module_is_pure():
    source = Path(__file__).resolve().parents[2] / "app/llm_access/_policy.py"
    tree = ast.parse(source.read_text())
    forbidden = ("sqlalchemy", "httpx", "app.db", "app.core.config", "app.models")
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names = [node.module]
        for name in names:
            assert not name.startswith(forbidden), name


def test_own_key_with_no_order_anywhere_gets_the_catalog_default_model():
    out = _select(user_keys=_keys("gemini", "groq"), admin_keys=_keys("nim"))
    assert [(e.provider, e.litellm_model, e.source) for e in out] == [
        ("gemini", "gemini/gemini-flash-latest", "user"),
        ("groq", "groq/openai/gpt-oss-120b", "user"),
    ]


def test_own_key_default_applies_when_the_admin_order_names_other_providers():
    out = _select(
        admin_order=_order("nim"),
        user_keys=_keys("groq"),
        admin_keys=_keys("nim"),
    )
    assert _pairs(out) == [("groq", "user")]
    assert out[0].litellm_model == "groq/openai/gpt-oss-120b"


def test_default_order_never_uses_admin_keys_and_respects_an_explicit_order():
    assert _select(admin_keys=_keys("gemini")) == []
    # An explicit personal order is honoured: no silent extras from other keys.
    out = _select(user_order=_order("nim"), user_keys=_keys("groq"))
    assert out == []


def test_local_key_without_a_base_url_is_not_a_default_route():
    out = _select(user_keys={"local": KeyMaterial(api_key="k", base_url=None)})
    assert out == []
    admin = AccessProfile(user_id=UID, is_admin=True)
    out = _select(admin, user_keys={"local": KeyMaterial(base_url="http://h/v1")})
    assert (out[0].litellm_model, out[0].api_base) == ("openai/llama3.1:8b", "http://h/v1")


def test_a_non_admins_local_credential_is_ignored_but_an_admins_is_used():
    local = {"local": KeyMaterial(base_url="http://h/v1")}
    order = [OrderEntry(provider="local", model="m")]
    assert _select(user_order=order, user_keys=local) == []
    assert _select(user_keys=local) == []  # nor as an implicit default route
    admin = AccessProfile(user_id=UID, is_admin=True)
    out = _select(admin, user_order=order, user_keys=local)
    assert (out[0].litellm_model, out[0].api_base) == ("openai/m", "http://h/v1")
