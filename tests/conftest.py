"""Shared test setup.

The shipped default profile is "pilot" (docs/PROFILES.md), which switches some features off.
Unit tests exercise every feature, so they run under "custom" (= only the defaults file and the
test's own settings count). tests/test_profiles.py tests the profiles themselves.
"""
import pytest


@pytest.fixture(autouse=True)
def _profile_custom(monkeypatch):
    monkeypatch.setenv("INTELKB_PROFILE", "custom")
    # Generated pages in English unless a test sets a language ([language] output; language.py)
    monkeypatch.setenv("INTELKB_LANGUAGE", "en")
    # An installed PC has config/settings.toml (copied from the example, every key explicit), which
    # would override profiles and tiers in tests. Tests see only the defaults and their own settings.
    from pathlib import Path
    monkeypatch.setenv("INTELKB_SETTINGS", str(Path(__file__).resolve().parent / "_no_settings.toml"))
