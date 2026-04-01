from __future__ import annotations

from perf_control_plane.domain.entities.runs import PerfTestRunEntity
from perf_control_plane.domain.entities.saved_test_plans import (
    SavedTestPlanDetailsEntity,
    SavedTestPlanEntity,
    TestPlanFolderDetailsEntity,
    TestPlanFolderEntity,
)
from perf_control_plane.domain.entities.test_plans import TestPlanEntity
from perf_control_plane.domain.services.saved_test_plan_service import SavedTestPlanService


class SavedTestPlanUseCase:
    def __init__(self, service: SavedTestPlanService) -> None:
        self._service = service

    async def create_plan_folder(
        self,
        folder: TestPlanFolderEntity,
    ) -> TestPlanFolderEntity:
        return await self._service.create_plan_folder(folder)

    async def list_plan_folders(self) -> list[TestPlanFolderEntity]:
        return await self._service.list_plan_folders()

    async def get_plan_folder_details(
        self,
        folder_id: str,
    ) -> TestPlanFolderDetailsEntity:
        return await self._service.get_plan_folder_details(folder_id)

    async def create_saved_plan(
        self,
        saved_plan: SavedTestPlanEntity,
    ) -> SavedTestPlanEntity:
        return await self._service.create_saved_plan(saved_plan)

    async def list_saved_plans(self) -> list[SavedTestPlanEntity]:
        return await self._service.list_saved_plans()

    async def list_starred_saved_plans(self) -> list[SavedTestPlanEntity]:
        return await self._service.list_starred_saved_plans()

    async def list_saved_plans_by_folder(
        self,
        folder_id: str,
    ) -> list[SavedTestPlanEntity]:
        return await self._service.list_saved_plans_by_folder(folder_id)

    async def get_saved_plan(self, plan_id: str) -> SavedTestPlanEntity:
        return await self._service.get_saved_plan(plan_id)

    async def move_saved_plan(
        self,
        plan_id: str,
        *,
        folder_id: str,
    ) -> SavedTestPlanEntity:
        return await self._service.move_saved_plan(plan_id, folder_id=folder_id)

    async def set_saved_plan_starred(
        self,
        plan_id: str,
        *,
        starred: bool,
    ) -> SavedTestPlanEntity:
        return await self._service.set_saved_plan_starred(plan_id, starred=starred)

    async def get_saved_plan_details(
        self,
        plan_id: str,
        *,
        recent_run_limit: int = 10,
    ) -> SavedTestPlanDetailsEntity:
        return await self._service.get_saved_plan_details(
            plan_id,
            recent_run_limit=recent_run_limit,
        )

    async def submit_run_from_saved_plan(
        self,
        plan_id: str,
        *,
        requested_by: str,
        test_plan_override: TestPlanEntity | None = None,
    ) -> PerfTestRunEntity:
        return await self._service.submit_run_from_saved_plan(
            plan_id,
            requested_by=requested_by,
            test_plan_override=test_plan_override,
        )

    async def save_and_run_saved_plan(
        self,
        saved_plan: SavedTestPlanEntity,
        *,
        requested_by: str,
    ) -> tuple[SavedTestPlanEntity, PerfTestRunEntity]:
        return await self._service.save_and_run_saved_plan(
            saved_plan,
            requested_by=requested_by,
        )
