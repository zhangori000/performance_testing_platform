from __future__ import annotations

from datetime import UTC, datetime

from pydantic import Field

from perf_control_plane.domain.entities.base import BaseModel
from perf_control_plane.domain.entities.runs import PerfTestRunEntity
from perf_control_plane.domain.entities.test_plans import TestPlanEntity


class TestPlanFolderEntity(BaseModel):
    id: str
    name: str
    owner_eid: str
    owner_name: str
    description: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TestPlanFolderDetailsEntity(BaseModel):
    folder: TestPlanFolderEntity
    saved_plans: list["SavedTestPlanEntity"] = Field(default_factory=list)


class SavedTestPlanEntity(BaseModel):
    id: str
    folder_id: str
    owner_eid: str
    owner_name: str
    name: str
    description: str | None = None
    is_starred: bool = False
    plan_template: TestPlanEntity
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SavedTestPlanDetailsEntity(BaseModel):
    saved_plan: SavedTestPlanEntity
    recent_runs: list[PerfTestRunEntity] = Field(default_factory=list)
