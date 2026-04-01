from __future__ import annotations

from perf_control_plane.domain.entities.runs import PerfTestRunEntity
from perf_control_plane.domain.entities.saved_test_plans import (
    SavedTestPlanDetailsEntity,
    SavedTestPlanEntity,
    TestPlanFolderDetailsEntity,
    TestPlanFolderEntity,
)
from perf_control_plane.domain.entities.test_plans import ScenarioWorkloadEntity, TestPlanEntity
from perf_control_plane.domain.ports.repositories import (
    SavedTestPlanRepository,
    RunRepository,
    ScenarioRepository,
    TestPlanFolderRepository,
)
from perf_control_plane.domain.services.run_service import RunService
from perf_control_plane.utils.ids import new_id


class SavedTestPlanService:
    def __init__(
        self,
        plan_folder_repository: TestPlanFolderRepository,
        saved_plan_repository: SavedTestPlanRepository,
        scenario_repository: ScenarioRepository,
        run_repository: RunRepository,
        run_service: RunService,
    ) -> None:
        self._plan_folder_repository = plan_folder_repository
        self._saved_plan_repository = saved_plan_repository
        self._scenario_repository = scenario_repository
        self._run_repository = run_repository
        self._run_service = run_service

    async def create_plan_folder(
        self,
        folder: TestPlanFolderEntity,
    ) -> TestPlanFolderEntity:
        return await self._plan_folder_repository.create(
            folder.model_copy(update={"id": new_id("folder")})
        )

    async def list_plan_folders(self) -> list[TestPlanFolderEntity]:
        return await self._plan_folder_repository.list()

    async def get_plan_folder_details(
        self,
        folder_id: str,
    ) -> TestPlanFolderDetailsEntity:
        folder = await self._plan_folder_repository.get(folder_id)
        saved_plans = await self._saved_plan_repository.list_by_folder(folder_id)
        return TestPlanFolderDetailsEntity(folder=folder, saved_plans=saved_plans)

    async def create_saved_plan(
        self,
        saved_plan: SavedTestPlanEntity,
    ) -> SavedTestPlanEntity:
        await self._plan_folder_repository.get(saved_plan.folder_id)
        plan_template = await self._enrich_plan_with_scenario_names(saved_plan.plan_template)
        return await self._saved_plan_repository.create(
            saved_plan.model_copy(
                update={
                    "id": new_id("plan"),
                    "plan_template": plan_template,
                }
            )
        )

    async def list_saved_plans(self) -> list[SavedTestPlanEntity]:
        return await self._saved_plan_repository.list()

    async def list_starred_saved_plans(self) -> list[SavedTestPlanEntity]:
        return await self._saved_plan_repository.list_starred()

    async def list_saved_plans_by_folder(
        self,
        folder_id: str,
    ) -> list[SavedTestPlanEntity]:
        await self._plan_folder_repository.get(folder_id)
        return await self._saved_plan_repository.list_by_folder(folder_id)

    async def get_saved_plan(self, plan_id: str) -> SavedTestPlanEntity:
        return await self._saved_plan_repository.get(plan_id)

    async def move_saved_plan(
        self,
        plan_id: str,
        *,
        folder_id: str,
    ) -> SavedTestPlanEntity:
        await self._plan_folder_repository.get(folder_id)
        await self._saved_plan_repository.get(plan_id)
        return await self._saved_plan_repository.move(plan_id, folder_id)

    async def set_saved_plan_starred(
        self,
        plan_id: str,
        *,
        starred: bool,
    ) -> SavedTestPlanEntity:
        await self._saved_plan_repository.get(plan_id)
        return await self._saved_plan_repository.set_starred(plan_id, starred)

    async def get_saved_plan_details(
        self,
        plan_id: str,
        *,
        recent_run_limit: int = 10,
    ) -> SavedTestPlanDetailsEntity:
        saved_plan = await self._saved_plan_repository.get(plan_id)
        recent_runs = await self._run_repository.list_recent_by_saved_plan(
            saved_plan_id=plan_id,
            limit=recent_run_limit,
        )
        return SavedTestPlanDetailsEntity(
            saved_plan=saved_plan,
            recent_runs=recent_runs,
        )

    async def submit_run_from_saved_plan(
        self,
        plan_id: str,
        *,
        requested_by: str,
        test_plan_override: TestPlanEntity | None = None,
    ) -> PerfTestRunEntity:
        saved_plan = await self._saved_plan_repository.get(plan_id)
        test_plan = (
            await self._enrich_plan_with_scenario_names(test_plan_override)
            if test_plan_override is not None
            else saved_plan.plan_template
        )
        return await self._run_service.submit_test_plan(
            test_plan=test_plan,
            requested_by=requested_by,
            saved_plan_id=saved_plan.id,
        )

    async def save_and_run_saved_plan(
        self,
        saved_plan: SavedTestPlanEntity,
        *,
        requested_by: str,
    ) -> tuple[SavedTestPlanEntity, PerfTestRunEntity]:
        created_plan = await self.create_saved_plan(saved_plan)
        run = await self.submit_run_from_saved_plan(
            created_plan.id,
            requested_by=requested_by,
        )
        return created_plan, run

    async def _enrich_plan_with_scenario_names(
        self,
        plan_template: TestPlanEntity | None,
    ) -> TestPlanEntity:
        if plan_template is None:
            raise ValueError("plan_template is required")

        workloads: list[ScenarioWorkloadEntity] = []
        for workload in plan_template.workloads:
            scenario = await self._scenario_repository.get(workload.scenario_id)
            workloads.append(
                workload.model_copy(update={"scenario_name": scenario.name})
            )
        return plan_template.model_copy(update={"workloads": workloads})
