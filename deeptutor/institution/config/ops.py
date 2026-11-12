"""``aven.config/v1`` operation vocabulary (B2). One Pydantic model per op.

Entities are referenced by natural ``key``, never by database id, which makes
re-applying idempotent. The list of operations is the future changeset
payload (I10). Membership changes are not config operations: people arrive
through invites and roster import, so no personal data sits in config files.

Additions to B2's table, both mechanical:
- ``new_definition_version`` opens version N of a definition (copying the
  latest published version), because B3 requires changes to a pinned version
  to target a new version and B2 had no operation that creates one.
- Node operations carry ``definition``; B2's example omitted it on
  ``add_activity_slot``, which is ambiguous with more than one definition.
"""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

KEY = re.compile(r"^[a-z0-9][a-z0-9_-]{0,62}$")
MAX_OPERATIONS = 2000


class _Op(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _key(value: str) -> str:
    if not KEY.match(value or ""):
        raise ValueError("keys are lowercase slugs: a-z, 0-9, '-', '_' (max 63)")
    return value


Key = Annotated[str, Field(max_length=63)]


class SetOrgProfile(_Op):
    op: Literal["set_org_profile"]
    display_name: str = Field(max_length=200)
    category: str | None = None
    legal_name: str | None = Field(default=None, max_length=300)


class CreateUnit(_Op):
    op: Literal["create_unit"]
    key: Key
    unit_label: str = Field(max_length=60)
    name: str = Field(max_length=200)
    parent: Key | None = None


class CreateDefinition(_Op):
    op: Literal["create_definition"]
    key: Key
    kind_label: str = Field(max_length=60)
    title: str = Field(max_length=300)
    system_of_record: str | None = Field(default=None, max_length=100)


class NewDefinitionVersion(_Op):
    op: Literal["new_definition_version"]
    definition: Key
    version: int = Field(ge=2)


class AddNode(_Op):
    op: Literal["add_node"]
    definition: Key
    key: Key
    node_label: str = Field(max_length=60)
    title: str = Field(max_length=300)
    parent: Key | None = None
    position: int = Field(default=0, ge=0)
    facets: dict[str, Any] = Field(default_factory=dict)
    objectives: list[str] = Field(default_factory=list)


class MoveNode(_Op):
    op: Literal["move_node"]
    definition: Key
    key: Key
    parent: Key | None = None
    position: int = Field(default=0, ge=0)


class SetNodeFacets(_Op):
    op: Literal["set_node_facets"]
    definition: Key
    key: Key
    facets: dict[str, Any]


class AddActivitySlot(_Op):
    op: Literal["add_activity_slot"]
    definition: Key
    node: Key
    key: Key
    slot_kind: str
    capability_template: str | None = None
    settings: dict[str, Any] = Field(default_factory=dict)


class PublishDefinitionVersion(_Op):
    op: Literal["publish_definition_version"]
    definition: Key
    version: int | None = Field(default=None, ge=1)


class CreateRun(_Op):
    op: Literal["create_run"]
    key: Key
    definition: Key
    version: int = Field(ge=1)
    display_label: str = Field(max_length=200)
    starts_on: date
    ends_on: date
    unit: Key | None = None
    system_of_record: str | None = None


class SetRunSchedule(_Op):
    op: Literal["set_run_schedule"]
    run: Key
    node: Key
    release_at: datetime
    session_at: datetime | None = None
    external_link: str | None = Field(default=None, max_length=500)

    @field_validator("external_link")
    @classmethod
    def _https(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("https://"):
            raise ValueError("external_link must be an https URL")
        return value


class UpgradeRun(_Op):
    op: Literal["upgrade_run"]
    run: Key
    version: int = Field(ge=1)


class CreateFramework(_Op):
    op: Literal["create_framework"]
    key: Key
    kind: str
    title: str = Field(max_length=300)
    version: str = Field(max_length=40)
    owner: Literal["tenant", "platform"] = "tenant"


class AddFrameworkNode(_Op):
    op: Literal["add_framework_node"]
    framework: Key
    code: str = Field(max_length=80)
    title: str = Field(max_length=300)
    parent: str | None = Field(default=None, max_length=80)
    facets: dict[str, Any] = Field(default_factory=dict)


class AddFrameworkEdge(_Op):
    op: Literal["add_framework_edge"]
    from_: str = Field(alias="from", max_length=150)  # "<framework>:<code>"
    to: str = Field(max_length=150)
    edge_type: str


class AlignNode(_Op):
    op: Literal["align_node"]
    definition: Key
    node: Key
    framework: Key
    code: str = Field(max_length=80)


class DefineRoleLabel(_Op):
    op: Literal["define_role_label"]
    role_key: Literal["owner", "admin", "advisor", "instructor", "learner"]
    label: str = Field(max_length=60)


ROSTER_COLUMNS = ("email", "given_name", "family_name", "role", "run", "external_user_id",
                  "adult_confirmed", "group")


class RosterPolicy(BaseModel):
    """``policy.roster`` (D2, D9): how this institution's roster export maps to
    the canonical columns. Adult confirmation is always per row (IP-D07)."""

    model_config = ConfigDict(extra="forbid")

    columns: dict[str, str] = Field(default_factory=dict)
    system_of_record: str | None = Field(default=None, max_length=100)
    rollback_hours: int = Field(default=72, ge=1, le=720)

    @field_validator("columns")
    @classmethod
    def _known(cls, value: dict[str, str]) -> dict[str, str]:
        unknown = sorted(set(value) - set(ROSTER_COLUMNS))
        if unknown:
            raise ValueError(f"unknown roster columns: {', '.join(unknown)}")
        if any(not header.strip() or len(header) > 120 for header in value.values()):
            raise ValueError("roster headers are 1-120 characters")
        return value


StaffRole = Literal["owner", "admin", "advisor"]


class VisibilityPolicy(BaseModel):
    """``policy.visibility`` (E8, IP-D10). Transcripts are never visible by role."""

    model_config = ConfigDict(extra="forbid")

    evidence_learner_level: list[StaffRole] = Field(default_factory=list)
    evidence_export: list[Literal["owner", "admin", "advisor", "instructor"]] = Field(default_factory=list)
    break_glass: Literal["disabled", "maker_checker"] = "maker_checker"
    break_glass_max_hours: int = Field(default=72, ge=1, le=168)


class QuotaPolicy(BaseModel):
    """``policy.quotas`` (E12, I12). Values come from Q-G; every key is required."""

    model_config = ConfigDict(extra="forbid")

    learner_daily_tokens: int = Field(gt=0)
    org_monthly_cost: float = Field(gt=0)
    concurrent_turns: int = Field(gt=0, le=1000)


class Rubric(BaseModel):
    """``activity_slot.settings.rubric`` (E7): criteria with a descriptor per band."""

    model_config = ConfigDict(extra="forbid")

    class Criterion(BaseModel):
        model_config = ConfigDict(extra="forbid")
        code: Key
        title: str = Field(max_length=200)
        bands: dict[Literal["not_yet", "developing", "meets", "exceeds"], str]

        @field_validator("bands")
        @classmethod
        def _all_bands(cls, value: dict) -> dict:
            if set(value) != {"not_yet", "developing", "meets", "exceeds"}:
                raise ValueError("every band needs a descriptor")
            if any(not text.strip() or len(text) > 500 for text in value.values()):
                raise ValueError("band descriptors are 1-500 characters")
            return value

    criteria: list[Criterion] = Field(min_length=1, max_length=12)


class SetPolicy(_Op):
    op: Literal["set_policy"]
    age_policy: Literal["adult_only"] | None = None  # minors blocked (IP-D07)
    visibility: VisibilityPolicy | None = None
    quotas: QuotaPolicy | None = None
    roster: RosterPolicy | None = None
    submissions: Literal["disabled", "formative_only"] | None = None  # Fintech C6


class CreateGroup(_Op):
    """A person group in a Run, e.g. a Demo Day team (D9). Structure only:
    members come from roster import or the group routes, never from config."""

    op: Literal["create_group"]
    key: Key
    run: Key
    label: str = Field(max_length=200)
    purpose: str | None = Field(default=None, max_length=200)


Operation = Annotated[
    SetOrgProfile | CreateUnit | CreateDefinition | NewDefinitionVersion | AddNode | MoveNode
    | SetNodeFacets | AddActivitySlot | PublishDefinitionVersion | CreateRun | SetRunSchedule
    | UpgradeRun | CreateFramework | AddFrameworkNode | AddFrameworkEdge | AlignNode
    | DefineRoleLabel | SetPolicy | CreateGroup,
    Field(discriminator="op"),
]

#: Operation families added by later slices register here (S5: content).
EXTRA_OPERATIONS: dict[str, type[BaseModel]] = {}


class ConfigFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_: Literal["aven.config/v1"] = Field(alias="schema")
    template: str = Field(pattern=r"^[a-z0-9-]+@\d+\.\d+\.\d+$")
    tenant: str
    facts: dict[str, Any] = Field(default_factory=dict)
    operations: list[dict[str, Any]] = Field(max_length=MAX_OPERATIONS)
