from __future__ import annotations

from datetime import datetime

from perf_control_plane.api.schemas.runs import RunResponse
from perf_control_plane.api.schemas.test_plans import TestPlanRequest
from perf_control_plane.domain.entities.base import BaseModel


class TestPlanFolderCreateRequest(BaseModel):
    name: str
    owner_eid: str
    owner_name: str
    description: str | None = None


class TestPlanFolderResponse(BaseModel):
    id: str
    name: str
    owner_eid: str
    owner_name: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


class SavedTestPlanCreateRequest(BaseModel):
    folder_id: str
    owner_eid: str
    owner_name: str
    name: str
    description: str | None = None
    is_starred: bool = False
    plan_template: TestPlanRequest


class SavedTestPlanResponse(BaseModel):
    id: str
    folder_id: str
    owner_eid: str
    owner_name: str
    name: str
    description: str | None = None
    is_starred: bool
    plan_template: TestPlanRequest
    created_at: datetime
    updated_at: datetime


class TestPlanFolderDetailsResponse(BaseModel):
    folder: TestPlanFolderResponse
    saved_plans: list[SavedTestPlanResponse]


class SavedTestPlanDetailsResponse(BaseModel):
    saved_plan: SavedTestPlanResponse
    recent_runs: list[RunResponse]


class RunFromSavedPlanRequest(BaseModel):
    requested_by: str
    test_plan_override: TestPlanRequest | None = None


class MoveSavedTestPlanRequest(BaseModel):
    folder_id: str


class SavedTestPlanCreateAndRunRequest(BaseModel):
    folder_id: str
    owner_eid: str
    owner_name: str
    name: str
    description: str | None = None
    is_starred: bool = False
    requested_by: str
    plan_template: TestPlanRequest


class SavedTestPlanCreateAndRunResponse(BaseModel):
    saved_plan: SavedTestPlanResponse
    run: RunResponse
