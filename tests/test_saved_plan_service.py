from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from perf_control_plane.config.settings import Settings
from perf_control_plane.domain.entities.endpoints import EndpointEntity, HttpMethod, RiskClass
from perf_control_plane.domain.entities.load_profiles import (
    BudgetSegmentEntity,
    BudgetRampProfileEntity,
)
from perf_control_plane.domain.entities.runs import (
    PerfTestRunEntity,
    RunQueryEntity,
    RunQueryResultEntity,
    RunStatus,
)
from perf_control_plane.domain.entities.saved_test_plans import (
    SavedTestPlanEntity,
    TestPlanFolderEntity as PlanFolderEntity,
)
from perf_control_plane.domain.entities.scenarios import (
    ScenarioEntity,
    ScenarioStepEntity,
)
from perf_control_plane.domain.entities.test_plans import (
    ScenarioWorkloadEntity,
    TestPlanEntity as PlanTemplateEntity,
    WorkloadExecutionSettingsEntity,
    WorkloadRole,
)
from perf_control_plane.domain.ports.repositories import (
    EndpointRepository,
    RunRepository,
    ScenarioRepository,
    SavedTestPlanRepository,
    TestPlanFolderRepository,
)
from perf_control_plane.domain.services.compiler_service import CompilerService
from perf_control_plane.domain.services.run_service import RunService
from perf_control_plane.domain.services.saved_test_plan_service import (
    SavedTestPlanService,
)
from perf_control_plane.infrastructure.execution_gateway import HttpExecutionGateway


class InMemoryEndpointRepository(EndpointRepository):
    def __init__(self, endpoints: dict[str, EndpointEntity]) -> None:
        self._endpoints = endpoints

    async def create(self, endpoint: EndpointEntity) -> EndpointEntity:
        self._endpoints[endpoint.id] = endpoint
        return endpoint

    async def get(self, endpoint_id: str) -> EndpointEntity:
        return self._endpoints[endpoint_id]

    async def list(self) -> list[EndpointEntity]:
        return list(self._endpoints.values())


class InMemoryScenarioRepository(ScenarioRepository):
    def __init__(self, scenarios: dict[str, ScenarioEntity]) -> None:
        self._scenarios = scenarios

    async def create(self, scenario: ScenarioEntity) -> ScenarioEntity:
        self._scenarios[scenario.id] = scenario
        return scenario

    async def get(self, scenario_id: str) -> ScenarioEntity:
        return self._scenarios[scenario_id]

    async def list(self) -> list[ScenarioEntity]:
        return list(self._scenarios.values())

    async def set_starred(self, scenario_id: str, starred: bool) -> ScenarioEntity:
        scenario = self._scenarios[scenario_id]
        updated = scenario.model_copy(update={"is_starred": starred})
        self._scenarios[scenario_id] = updated
        return updated

    async def list_starred(self) -> list[ScenarioEntity]:
        return [item for item in self._scenarios.values() if item.is_starred]


class InMemoryRunRepository(RunRepository):
    def __init__(self) -> None:
        self._runs: dict[str, PerfTestRunEntity] = {}

    async def create(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        self._runs[run.id] = run
        return run

    async def update(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        self._runs[run.id] = run
        return run

    async def get(self, run_id: str) -> PerfTestRunEntity:
        return self._runs[run_id]

    async def list(self) -> list[PerfTestRunEntity]:
        return sorted(self._runs.values(), key=lambda item: item.created_at, reverse=True)

    async def list_recent(self, limit: int) -> list[PerfTestRunEntity]:
        return (await self.list())[:limit]

    async def list_recent_by_saved_plan(
        self,
        saved_plan_id: str,
        limit: int,
    ) -> list[PerfTestRunEntity]:
        runs = [
            item
            for item in self._runs.values()
            if item.saved_plan_id == saved_plan_id
        ]
        runs.sort(key=lambda item: item.created_at, reverse=True)
        return runs[:limit]

    async def query(self, query: RunQueryEntity) -> RunQueryResultEntity:
        items = await self.list()
        if query.status is not None:
            items = [item for item in items if item.status == query.status]
        if query.environment is not None:
            items = [item for item in items if item.environment == query.environment]
        if query.requested_by is not None:
            items = [item for item in items if item.requested_by == query.requested_by]
        if query.saved_plan_id is not None:
            items = [item for item in items if item.saved_plan_id == query.saved_plan_id]
        if query.test_plan_name_contains is not None:
            needle = query.test_plan_name_contains.lower()
            items = [item for item in items if needle in item.test_plan_name.lower()]
        if query.created_after is not None:
            items = [item for item in items if item.created_at >= query.created_after]
        if query.created_before is not None:
            items = [item for item in items if item.created_at <= query.created_before]
        if query.is_rerun is not None:
            items = [item for item in items if item.is_rerun == query.is_rerun]
        total = len(items)
        paged_items = items[query.offset : query.offset + query.limit]
        return RunQueryResultEntity(
            items=paged_items,
            total=total,
            limit=query.limit,
            offset=query.offset,
        )


class InMemoryPlanFolderRepository(TestPlanFolderRepository):
    def __init__(self) -> None:
        self._folders: dict[str, PlanFolderEntity] = {}

    async def create(self, folder: PlanFolderEntity) -> PlanFolderEntity:
        self._folders[folder.id] = folder
        return folder

    async def get(self, folder_id: str) -> PlanFolderEntity:
        return self._folders[folder_id]

    async def list(self) -> list[PlanFolderEntity]:
        return list(self._folders.values())


class InMemorySavedPlanRepository(SavedTestPlanRepository):
    def __init__(self) -> None:
        self._configs: dict[str, SavedTestPlanEntity] = {}

    async def create(self, saved_plan: SavedTestPlanEntity) -> SavedTestPlanEntity:
        self._configs[saved_plan.id] = saved_plan
        return saved_plan

    async def get(self, plan_id: str) -> SavedTestPlanEntity:
        return self._configs[plan_id]

    async def list(self) -> list[SavedTestPlanEntity]:
        return list(self._configs.values())

    async def list_by_folder(self, folder_id: str) -> list[SavedTestPlanEntity]:
        return [
            item for item in self._configs.values() if item.folder_id == folder_id
        ]

    async def move(self, plan_id: str, folder_id: str) -> SavedTestPlanEntity:
        saved_plan = self._configs[plan_id]
        updated = saved_plan.model_copy(
            update={"folder_id": folder_id, "updated_at": datetime.now(UTC)}
        )
        self._configs[plan_id] = updated
        return updated

    async def set_starred(self, plan_id: str, starred: bool) -> SavedTestPlanEntity:
        saved_plan = self._configs[plan_id]
        updated = saved_plan.model_copy(
            update={"is_starred": starred, "updated_at": datetime.now(UTC)}
        )
        self._configs[plan_id] = updated
        return updated

    async def list_starred(self) -> list[SavedTestPlanEntity]:
        return [item for item in self._configs.values() if item.is_starred]


def _stub_gateway() -> HttpExecutionGateway:
    return HttpExecutionGateway(
        settings=Settings(
            executor_mode="stub",
            executor_base_url="https://stub-executor.example",
        ),
        http_client=None,
    )


def _endpoints() -> dict[str, EndpointEntity]:
    return {
        "ep_provision": EndpointEntity(
            id="ep_provision",
            service_name="ledger",
            method=HttpMethod.POST,
            path="/provision",
            owner_team="ledger",
            risk_class=RiskClass.MODERATE,
        ),
        "ep_post": EndpointEntity(
            id="ep_post",
            service_name="ledger",
            method=HttpMethod.POST,
            path="/post",
            owner_team="ledger",
            risk_class=RiskClass.MODERATE,
        ),
        "ep_eod": EndpointEntity(
            id="ep_eod",
            service_name="ledger",
            method=HttpMethod.POST,
            path="/end_of_day",
            owner_team="ledger",
            risk_class=RiskClass.EXPENSIVE,
        ),
    }


def test_saved_plan_links_recent_plan_runs_and_stub_workload_metrics():
    async def scenario() -> None:
        setup_scenario = ScenarioEntity(
            id="scenario_setup",
            name="provision_accounts",
            owner_eid="eid_alice",
            owner_name="Alice",
            steps=[
                ScenarioStepEntity(
                    name="provision",
                    endpoint_id="ep_provision",
                ),
            ],
        )
        measured_scenario = ScenarioEntity(
            id="scenario_main",
            name="post_then_eod",
            owner_eid="eid_alice",
            owner_name="Alice",
            steps=[
                ScenarioStepEntity(
                    name="post",
                    endpoint_id="ep_post",
                ),
                ScenarioStepEntity(
                    name="eod",
                    endpoint_id="ep_eod",
                ),
            ],
        )
        scenario_repository = InMemoryScenarioRepository(
            {
                setup_scenario.id: setup_scenario,
                measured_scenario.id: measured_scenario,
            }
        )
        run_repository = InMemoryRunRepository()
        run_service = RunService(
            run_repository=run_repository,
            scenario_repository=scenario_repository,
            endpoint_repository=InMemoryEndpointRepository(_endpoints()),
            compiler_service=CompilerService(),
            execution_gateway=_stub_gateway(),
        )
        service = SavedTestPlanService(
            plan_folder_repository=InMemoryPlanFolderRepository(),
            saved_plan_repository=InMemorySavedPlanRepository(),
            scenario_repository=scenario_repository,
            run_repository=run_repository,
            run_service=run_service,
        )

        folder = await service.create_plan_folder(
            PlanFolderEntity(
                id="",
                name="ledger-shared",
                owner_eid="eid_alice",
                owner_name="Alice",
                description="Reusable ledger plans",
            )
        )
        saved_plan = await service.create_saved_plan(
            SavedTestPlanEntity(
                id="",
                folder_id=folder.id,
                owner_eid="eid_alice",
                owner_name="Alice",
                name="east-coast-ramp",
                description="Baseline sequential plan",
                plan_template=PlanTemplateEntity(
                    name="ledger-vx-east",
                    environment="perf-cell-a",
                    workloads=[
                        ScenarioWorkloadEntity(
                            name="preload",
                            scenario_id=setup_scenario.id,
                            role=WorkloadRole.SETUP,
                            execution_settings=WorkloadExecutionSettingsEntity(
                                budget_segments=[
                                    BudgetSegmentEntity(
                                        share=1.0,
                                        scenario_starts_per_second=500,
                                    ),
                                ],
                                max_total_scenario_starts=25_000,
                            ),
                        ),
                        ScenarioWorkloadEntity(
                            name="measure",
                            scenario_id=measured_scenario.id,
                            role=WorkloadRole.MEASURED,
                            execution_settings=WorkloadExecutionSettingsEntity(
                                budget_ramp_profile=BudgetRampProfileEntity(
                                    part_count=3,
                                    initial_scenario_starts_per_second=1000,
                                    step_size=250,
                                ),
                                max_total_scenario_starts=120_000,
                            ),
                        ),
                    ],
                ),
            )
        )

        run = await service.submit_run_from_saved_plan(
            saved_plan.id,
            requested_by="bob",
        )
        details = await service.get_saved_plan_details(saved_plan.id)

        assert details.saved_plan.folder_id == folder.id
        assert details.saved_plan.plan_template.workloads[0].scenario_name == "provision_accounts"
        assert details.saved_plan.plan_template.workloads[1].scenario_name == "post_then_eod"
        assert run.status.value == "completed"
        assert run.aggregate_metrics is not None
        assert len(run.workload_results) == 2
        assert len(details.recent_runs) == 1
        assert details.recent_runs[0].saved_plan_id == saved_plan.id
        assert details.recent_runs[0].workload_results[1].p95_ms is not None

    asyncio.run(scenario())


def test_saved_plan_can_be_starred_moved_and_saved_and_run():
    async def scenario() -> None:
        setup_scenario = ScenarioEntity(
            id="scenario_setup",
            name="provision_accounts",
            owner_eid="eid_alice",
            owner_name="Alice",
            steps=[
                ScenarioStepEntity(
                    name="provision",
                    endpoint_id="ep_provision",
                ),
            ],
        )
        scenario_repository = InMemoryScenarioRepository(
            {
                setup_scenario.id: setup_scenario,
            }
        )
        run_repository = InMemoryRunRepository()
        run_service = RunService(
            run_repository=run_repository,
            scenario_repository=scenario_repository,
            endpoint_repository=InMemoryEndpointRepository(_endpoints()),
            compiler_service=CompilerService(),
            execution_gateway=_stub_gateway(),
        )
        service = SavedTestPlanService(
            plan_folder_repository=InMemoryPlanFolderRepository(),
            saved_plan_repository=InMemorySavedPlanRepository(),
            scenario_repository=scenario_repository,
            run_repository=run_repository,
            run_service=run_service,
        )

        folder_a = await service.create_plan_folder(
            PlanFolderEntity(
                id="",
                name="folder-a",
                owner_eid="eid_alice",
                owner_name="Alice",
            )
        )
        folder_b = await service.create_plan_folder(
            PlanFolderEntity(
                id="",
                name="folder-b",
                owner_eid="eid_alice",
                owner_name="Alice",
            )
        )
        created_plan, run = await service.save_and_run_saved_plan(
            SavedTestPlanEntity(
                id="",
                folder_id=folder_a.id,
                owner_eid="eid_alice",
                owner_name="Alice",
                name="save-and-run-plan",
                description="created and run together",
                is_starred=False,
                plan_template=PlanTemplateEntity(
                    name="save-and-run-plan",
                    environment="perf-cell-a",
                    workloads=[
                        ScenarioWorkloadEntity(
                            name="preload",
                            scenario_id=setup_scenario.id,
                            role=WorkloadRole.SETUP,
                            execution_settings=WorkloadExecutionSettingsEntity(
                                budget_segments=[
                                    BudgetSegmentEntity(
                                        share=1.0,
                                        scenario_starts_per_second=250,
                                    )
                                ],
                                max_total_scenario_starts=1_000,
                            ),
                        )
                    ],
                ),
            ),
            requested_by="alice",
        )

        starred_plan = await service.set_saved_plan_starred(created_plan.id, starred=True)
        moved_plan = await service.move_saved_plan(created_plan.id, folder_id=folder_b.id)
        starred_saved_plans = await service.list_starred_saved_plans()

        assert run.saved_plan_id == created_plan.id
        assert starred_plan.is_starred is True
        assert moved_plan.folder_id == folder_b.id
        assert [item.id for item in starred_saved_plans] == [created_plan.id]

    asyncio.run(scenario())


def test_run_query_filters_and_pagination_work_for_dashboard():
    async def scenario() -> None:
        run_repository = InMemoryRunRepository()
        run_service = RunService(
            run_repository=run_repository,
            scenario_repository=InMemoryScenarioRepository({}),
            endpoint_repository=InMemoryEndpointRepository({}),
            compiler_service=CompilerService(),
            execution_gateway=_stub_gateway(),
        )
        base_time = datetime.now(UTC)
        base_plan = PlanTemplateEntity(
            name="baseline-plan",
            environment="perf-cell-a",
            workloads=[
                ScenarioWorkloadEntity(
                    name="w1",
                    scenario_id="scenario-any",
                    role=WorkloadRole.MEASURED,
                    execution_settings=WorkloadExecutionSettingsEntity(
                        budget_segments=[
                            BudgetSegmentEntity(share=1.0, scenario_starts_per_second=100)
                        ],
                        max_total_scenario_starts=1_000,
                    ),
                )
            ],
        )

        for index, data in enumerate(
            [
                ("run-1", "alpha-plan", "alice", "perf-a", RunStatus.COMPLETED, "plan-a", False, 0),
                ("run-2", "beta-plan", "alice", "perf-a", RunStatus.FAILED, "plan-a", True, 1),
                ("run-3", "gamma-plan", "bob", "perf-b", RunStatus.RUNNING, "plan-b", False, 2),
            ]
        ):
            (
                run_id,
                plan_name,
                requested_by,
                environment,
                status,
                saved_plan_id,
                is_rerun,
                day_offset,
            ) = data
            created_at = base_time + timedelta(days=day_offset)
            await run_repository.create(
                PerfTestRunEntity(
                    id=run_id,
                    test_plan_name=plan_name,
                    saved_plan_id=saved_plan_id,
                    environment=environment,
                    requested_by=requested_by,
                    status=status,
                    is_rerun=is_rerun,
                    plan_snapshot=base_plan,
                    compiled_plan={
                        "plan_name": plan_name,
                        "requested_by": requested_by,
                        "environment": environment,
                        "workloads": [],
                        "validation_notes": [],
                    },
                    created_at=created_at,
                    updated_at=created_at,
                )
            )

        result = await run_service.query_runs(
            RunQueryEntity(
                requested_by="alice",
                environment="perf-a",
                saved_plan_id="plan-a",
                created_after=base_time - timedelta(minutes=1),
                created_before=base_time + timedelta(days=1, hours=1),
                limit=1,
                offset=0,
            )
        )
        failure_result = await run_service.query_runs(
            RunQueryEntity(
                status=RunStatus.FAILED,
                is_rerun=True,
                test_plan_name_contains="beta",
                limit=20,
                offset=0,
            )
        )

        assert result.total == 2
        assert len(result.items) == 1
        assert result.items[0].id == "run-2"
        assert failure_result.total == 1
        assert failure_result.items[0].id == "run-2"

    asyncio.run(scenario())
