from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Apply(Input):
    cover_note: str = Field(default="", max_length=2000)


class Decision(Input):
    status: Literal["SHORTLISTED", "ACCEPTED", "REJECTED"]


class Batch(Input):
    application_ids: list[PositiveInt] = Field(min_length=1, max_length=500)
    action: Literal["SHORTLIST", "ACCEPT", "REJECT"]

    @field_validator("application_ids")
    @classmethod
    def distinct(cls, ids):
        if len(set(ids)) != len(ids):
            raise ValueError("Select each application once")
        return ids
