"""Deterministic reconstruction safeguards. All examples are synthetic."""
import asyncio

import pytest

from app.services import reconstruction_service as rules


@pytest.mark.parametrize("original, proposed, category", [
    ("I do not want tea or coffee", "I do want tea or not coffee", "negation"),
    ("I can’t go", "I can go", "negation"),
    ("नहीं नहीं जाओ", "नहीं जाओ", "negation"),
    ("Call Maya then Riya", "Call Riya then Maya", "name"),
    ("Give me half", "Give me double", "number"),
    ("Change by -5%", "Change by 5%", "number"),
    ("I need 1/2", "I need 1.2", "number"),
    ("मुझे चार चाहिए", "मुझे पाँच चाहिए", "number"),
])
def test_semantic_categories(original, proposed, category):
    assert not rules.guard_scores(original, proposed)[category]


def test_repetition_and_roles_even_with_aliases():
    assert rules.violates_guards("I called him", "He called me")
    assert rules.violates_guards("please wait wait", "please wait")
    assert rules.violates_guards("Call Maya then Riya", "Call Riya then Maya",
                                 {"maya": "Riya", "riya": "Maya"})


def test_no_alias_override_of_medication():
    original = "Take aspirin 5 mg"
    mapping = {"aspirin": "ibuprofen"}
    result = rules.rules_only_suggestion(original, mapping)
    assert result["abstained"] and result["proposed_text"] == original
    assert not rules.guard_scores(original, "Take ibuprofen 5 mg", mapping)["medical"]


def test_literal_non_cascading_spelling_and_candidates():
    text = "Call Arav, Aarav, Sarav, Arav’s and Arav2"
    mapping = {"arav": "Aarav", "aarav": "Aaravv", "call": r"\1", "": "unsafe"}
    out = rules.rules_only_suggestion(text, mapping)
    expected = "Call Aarav, Aaravv, Sarav, Arav’s and Arav2"
    assert out["proposed_text"] == expected + "."
    assert "unchanged" not in out["explanation"]
    vocab = next(c for c in rules.label_candidates(text, mapping, out) if c["source"] == "vocab")
    assert vocab["text"] == expected and vocab["usable"]


def test_unicode_and_conflicting_tokens():
    out = rules.rules_only_suggestion("  शाम  शामली।", {"शाम": "श्याम"})
    assert out["original_text"] == "  शाम  शामली।"
    assert out["proposed_text"] == "श्याम शामली।"
    assert rules.rules_only_suggestion("Call Ana", {"ana": "Anna", "Ana": "Anaa"})["proposed_text"] == "Call Ana."


@pytest.mark.parametrize("local", [False, True])
def test_private_and_failed_provider_escalate(monkeypatch, local):
    calls = []

    async def unavailable(*args, **kwargs):
        calls.append(True)
        raise RuntimeError("synthetic")

    monkeypatch.setattr(rules.settings, "META_API_KEY", "fixture")
    monkeypatch.setattr(rules.muse_spark_service, "reconstruct", unavailable)
    out, status = asyncio.run(rules.suggest(
        "I want water", {}, [], "en", "",
        context={"uncertainty": [{"severity": "risk", "kind": "meaning_divergence"}]},
        local_only=local))
    assert calls == ([] if local else [True])
    assert out["provider"] == status.name == ("local-rules" if local else "dev-fallback")
    assert not status.live and out["meaning_risk"] == "medium" and out["needs_clarification"]
    if not local:
        assert "unavailable" in out["explanation"]
