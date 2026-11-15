"""Personal resource discovery in a deployment with no local-admin workspace."""

from collections import Counter

import pytest

from deeptutor.multi_user import missing_user
from deeptutor.multi_user.knowledge_access import current_kb_manager, list_visible_knowledge_bases
from deeptutor.multi_user.partner_access import visible_partner_cards, visible_partners
from deeptutor.services.workspace.resources import resource_catalog


@pytest.fixture
def institutional_person(as_user, monkeypatch):
    monkeypatch.setattr(missing_user, "_fail_closed", True)
    monkeypatch.setattr(missing_user, "_counts", Counter())
    with as_user("institution-person"):
        yield


def test_empty_personal_knowledge_catalog_does_not_open_admin_store(institutional_person):
    assert list_visible_knowledge_bases() == []
    assert missing_user.context_fallback_total() == 0


def test_personal_knowledge_catalog_keeps_own_knowledge_bases(institutional_person):
    current_kb_manager().register_connected_entry(
        "my-notes", {"type": "obsidian", "vault_path": "/unused"}
    )
    entries = list_visible_knowledge_bases()
    assert [(entry["id"], entry["source"], entry["assigned"]) for entry in entries] == [
        ("user:kb:my-notes", "user", False)
    ]
    assert missing_user.context_fallback_total() == 0


def test_workspace_resource_catalog_lists_owned_resources_without_admin_store(institutional_person):
    current_kb_manager().register_connected_entry(
        "my-notes", {"type": "obsidian", "vault_path": "/unused"}
    )
    catalog = resource_catalog()
    assert [entry["id"] for entry in catalog["knowledge_bases"]] == ["account:kb:my-notes"]
    assert catalog["mcp"] == []
    assert all(entry["source"] in {"account", "builtin"} for entry in catalog["skills"])
    assert missing_user.context_fallback_total() == 0


def test_partner_discovery_has_no_legacy_admin_catalog_in_this_profile(institutional_person):
    assert visible_partners() == []
    assert visible_partner_cards() == []
    assert missing_user.context_fallback_total() == 0


@pytest.mark.asyncio
async def test_chat_resource_route_handlers_succeed_for_empty_personal_catalogs(
    institutional_person,
):
    from deeptutor.api.routers.knowledge import list_knowledge_bases_proxy_alias
    from deeptutor.api.routers.partners import list_partners
    from deeptutor.api.routers.workspace import workspace_resource_catalog

    assert await list_knowledge_bases_proxy_alias() == []
    assert await list_partners() == []
    assert (await workspace_resource_catalog())["knowledge_bases"] == []
    assert missing_user.context_fallback_total() == 0


def test_owned_knowledge_bases_stay_private_between_persons(institutional_person, as_user):
    current_kb_manager().register_connected_entry(
        "private-notes", {"type": "obsidian", "vault_path": "/unused"}
    )
    with as_user("another-person"):
        assert list_visible_knowledge_bases() == []
        assert resource_catalog()["knowledge_bases"] == []
    assert [item["id"] for item in list_visible_knowledge_bases()] == ["user:kb:private-notes"]
    assert missing_user.context_fallback_total() == 0


@pytest.mark.parametrize("collector", [list_visible_knowledge_bases, visible_partners])
def test_resource_discovery_still_refuses_missing_person_context(
    institutional_person,
    collector,
):
    from deeptutor.multi_user.context import _current_user

    token = _current_user.set(None)
    try:
        with pytest.raises(missing_user.MissingContextError):
            collector()
    finally:
        _current_user.reset(token)
    assert missing_user.context_fallback_total() == 1


def test_unavailable_legacy_admin_grants_do_not_break_personal_discovery(
    institutional_person,
    monkeypatch,
):
    from deeptutor.multi_user import knowledge_access, partner_access

    monkeypatch.setattr(
        knowledge_access,
        "load_grant",
        lambda _uid: {
            "knowledge_bases": [{"resource_id": "admin:kb:legacy"}],
        },
    )
    monkeypatch.setattr(
        partner_access,
        "load_grant",
        lambda _uid: {
            "partners": [{"partner_id": "legacy"}],
        },
    )
    assert list_visible_knowledge_bases() == []
    assert visible_partners() == []
    assert missing_user.context_fallback_total() == 0
