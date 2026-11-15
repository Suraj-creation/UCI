"""Bounded, non-roster form payload for the institution setup studio."""
from pydantic import BaseModel, ConfigDict, Field


class StudioModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OrganizationInput(StudioModel):
    display_name: str = Field(default="", max_length=200)
    category: str = Field(default="training_provider", max_length=60)


class SessionInput(StudioModel):
    title: str = Field(default="", max_length=300)
    key: str = Field(default="", max_length=63)
    activity: str = Field(default="concept", max_length=40)


class ProgrammeInput(StudioModel):
    existing_key: str = Field(default="", max_length=63)
    title: str = Field(default="", max_length=300)
    key: str = Field(default="", max_length=63)
    sessions: list[SessionInput] = Field(default_factory=list, max_length=200)


class CohortInput(StudioModel):
    label: str = Field(default="", max_length=200)
    key: str = Field(default="", max_length=63)
    starts_on: str = Field(default="", max_length=10)
    ends_on: str = Field(default="", max_length=10)


class FactsInput(StudioModel):
    age_policy: str = Field(default="", max_length=32)
    content_rights_attested_by: str = Field(default="", max_length=500)


class StudioBody(StudioModel):
    organization: OrganizationInput = Field(default_factory=OrganizationInput)
    programme: ProgrammeInput = Field(default_factory=ProgrammeInput)
    cohort: CohortInput = Field(default_factory=CohortInput)
    facts: FactsInput = Field(default_factory=FactsInput)
