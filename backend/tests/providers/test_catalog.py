"""Catalog is pure: names, aliases, prefixes and docs URLs for all providers."""

import pytest

from app.providers import ProviderId, all_providers, get_provider


def test_catalog_covers_every_provider_id():
    assert {meta.id for meta in all_providers()} == set(ProviderId)


def test_catalog_metadata_is_complete():
    for meta in all_providers():
        assert meta.display_name
        assert meta.default_alias
        # The local provider authenticates by base URL, so it has no key prefixes.
        assert meta.key_prefixes or meta.id is ProviderId.LOCAL
        assert meta.docs_url.startswith("https://")


def test_expected_key_prefixes():
    assert get_provider(ProviderId.GROQ).key_prefixes == ("gsk_",)
    assert get_provider(ProviderId.GEMINI).key_prefixes == ("AIza", "AQ.")
    assert get_provider(ProviderId.OPENROUTER).key_prefixes == ("sk-or-v1-",)
    assert get_provider(ProviderId.NIM).key_prefixes == ("nvapi-",)


def test_default_aliases_are_distinct_and_scoped():
    aliases = [get_provider(pid).default_alias for pid in ProviderId]
    assert len(aliases) == len(set(aliases))
    assert get_provider(ProviderId.GROQ).default_alias.startswith("groq/")
    assert get_provider(ProviderId.GEMINI).default_alias.startswith("gemini/")
    assert get_provider(ProviderId.OPENROUTER).default_alias.startswith("openrouter/")
    assert get_provider(ProviderId.NIM).default_alias.startswith("nim/")


def test_get_provider_accepts_plain_string():
    assert get_provider("openrouter").display_name == "OpenRouter"


def test_unknown_provider_raises_key_error():
    with pytest.raises(KeyError):
        get_provider("bogus")
