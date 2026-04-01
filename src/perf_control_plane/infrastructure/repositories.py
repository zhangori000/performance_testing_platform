from __future__ import annotations

from datetime import UTC, datetime
from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from perf_control_plane.domain.entities.endpoints import EndpointEntity
from perf_control_plane.domain.entities.runs import (
    PerfTestRunEntity,
    RunQueryEntity,
    RunQueryResultEntity,
)
from perf_control_plane.domain.entities.saved_test_plans import (
    SavedTestPlanEntity,
    TestPlanFolderEntity,
)
from perf_control_plane.domain.entities.scenarios import ScenarioEntity
from perf_control_plane.domain.exceptions import NotFoundError
from perf_control_plane.domain.ports.repositories import (
    EndpointRepository,
    RunRepository,
    ScenarioRepository,
    SavedTestPlanRepository,
    TestPlanFolderRepository,
)
from perf_control_plane.infrastructure.models import (
    EndpointModel,
    RunModel,
    ScenarioModel,
    SavedTestPlanModel,
    TestPlanFolderModel,
)

ModelT = TypeVar("ModelT")


class SqlAlchemyRepository(Generic[ModelT]):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _commit(self) -> None:
        await self._session.commit()


class SqlAlchemyEndpointRepository(
    SqlAlchemyRepository[EndpointModel],
    EndpointRepository,
):
    async def create(self, endpoint: EndpointEntity) -> EndpointEntity:
        model = EndpointModel(**endpoint.to_dict())
        self._session.add(model)
        await self._commit()
        await self._session.refresh(model)
        return EndpointEntity.from_model(model)

    async def get(self, endpoint_id: str) -> EndpointEntity:
        model = await self._session.get(EndpointModel, endpoint_id)
        if model is None:
            raise NotFoundError(f"endpoint not found: {endpoint_id}")
        return EndpointEntity.from_model(model)

    async def list(self) -> list[EndpointEntity]:
        rows = await self._session.execute(
            select(EndpointModel).order_by(EndpointModel.service_name)
        )
        return [EndpointEntity.from_model(item) for item in rows.scalars().all()]


class SqlAlchemyScenarioRepository(
    SqlAlchemyRepository[ScenarioModel],
    ScenarioRepository,
):
    async def create(self, scenario: ScenarioEntity) -> ScenarioEntity:
        model = ScenarioModel(
            id=scenario.id,
            name=scenario.name,
            owner_eid=scenario.owner_eid,
            owner_name=scenario.owner_name,
            description=scenario.description,
            is_starred=scenario.is_starred,
            steps_json=[step.to_dict(exclude_none=True) for step in scenario.steps],
            created_at=scenario.created_at,
            updated_at=scenario.updated_at,
        )
        self._session.add(model)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def get(self, scenario_id: str) -> ScenarioEntity:
        model = await self._session.get(ScenarioModel, scenario_id)
        if model is None:
            raise NotFoundError(f"scenario not found: {scenario_id}")
        return self._to_entity(model)

    async def list(self) -> list[ScenarioEntity]:
        rows = await self._session.execute(
            select(ScenarioModel).order_by(ScenarioModel.created_at.desc())
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def set_starred(self, scenario_id: str, starred: bool) -> ScenarioEntity:
        model = await self._session.get(ScenarioModel, scenario_id)
        if model is None:
            raise NotFoundError(f"scenario not found: {scenario_id}")
        model.is_starred = starred
        model.updated_at = datetime.now(UTC)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def list_starred(self) -> list[ScenarioEntity]:
        rows = await self._session.execute(
            select(ScenarioModel)
            .where(ScenarioModel.is_starred.is_(True))
            .order_by(ScenarioModel.updated_at.desc())
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    def _to_entity(self, model: ScenarioModel) -> ScenarioEntity:
        return ScenarioEntity(
            id=model.id,
            name=model.name,
            owner_eid=model.owner_eid,
            owner_name=model.owner_name,
            description=model.description,
            is_starred=model.is_starred,
            steps=model.steps_json,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SqlAlchemyRunRepository(
    SqlAlchemyRepository[RunModel],
    RunRepository,
):
    async def create(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        model = self._to_model(run)
        self._session.add(model)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def update(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        model = await self._session.get(RunModel, run.id)
        if model is None:
            raise NotFoundError(f"run not found: {run.id}")
        updated_model = self._to_model(run)
        for attribute in (
            "test_plan_name",
            "saved_plan_id",
            "environment",
            "requested_by",
            "status",
            "is_rerun",
            "plan_snapshot_json",
            "compiled_plan_json",
            "validation_notes_json",
            "external_submission_json",
            "aggregate_metrics_json",
            "workload_results_json",
            "updated_at",
        ):
            setattr(model, attribute, getattr(updated_model, attribute))
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def get(self, run_id: str) -> PerfTestRunEntity:
        model = await self._session.get(RunModel, run_id)
        if model is None:
            raise NotFoundError(f"run not found: {run_id}")
        return self._to_entity(model)

    async def list(self) -> list[PerfTestRunEntity]:
        rows = await self._session.execute(select(RunModel).order_by(RunModel.created_at.desc()))
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def list_recent(self, limit: int) -> list[PerfTestRunEntity]:
        rows = await self._session.execute(
            select(RunModel).order_by(RunModel.created_at.desc()).limit(limit)
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def list_recent_by_saved_plan(
        self,
        saved_plan_id: str,
        limit: int,
    ) -> list[PerfTestRunEntity]:
        rows = await self._session.execute(
            select(RunModel)
            .where(RunModel.saved_plan_id == saved_plan_id)
            .order_by(RunModel.created_at.desc())
            .limit(limit)
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def query(self, query: RunQueryEntity) -> RunQueryResultEntity:
        filters = self._build_run_filters(query)
        item_rows = await self._session.execute(
            select(RunModel)
            .where(*filters)
            .order_by(RunModel.created_at.desc())
            .offset(query.offset)
            .limit(query.limit)
        )
        count_rows = await self._session.execute(
            select(func.count())
            .select_from(RunModel)
            .where(*filters)
        )
        items = [self._to_entity(item) for item in item_rows.scalars().all()]
        total = count_rows.scalar_one()
        return RunQueryResultEntity(
            items=items,
            total=total,
            limit=query.limit,
            offset=query.offset,
        )

    def _to_model(self, run: PerfTestRunEntity) -> RunModel:
        return RunModel(
            id=run.id,
            test_plan_name=run.test_plan_name,
            saved_plan_id=run.saved_plan_id,
            environment=run.environment,
            requested_by=run.requested_by,
            status=run.status.value,
            is_rerun=run.is_rerun,
            plan_snapshot_json=run.plan_snapshot.to_dict(exclude_none=True),
            compiled_plan_json=run.compiled_plan.to_dict(exclude_none=True),
            validation_notes_json=run.validation_notes,
            external_submission_json=(
                run.external_submission.to_dict(exclude_none=True)
                if run.external_submission
                else None
            ),
            aggregate_metrics_json=(
                run.aggregate_metrics.to_dict(exclude_none=True)
                if run.aggregate_metrics
                else None
            ),
            workload_results_json=[
                item.to_dict(exclude_none=True) for item in run.workload_results
            ],
            created_at=run.created_at,
            updated_at=run.updated_at,
        )

    def _to_entity(self, model: RunModel) -> PerfTestRunEntity:
        return PerfTestRunEntity(
            id=model.id,
            test_plan_name=model.test_plan_name,
            saved_plan_id=model.saved_plan_id,
            environment=model.environment,
            requested_by=model.requested_by,
            status=model.status,
            is_rerun=model.is_rerun,
            plan_snapshot=model.plan_snapshot_json,
            compiled_plan=model.compiled_plan_json,
            validation_notes=model.validation_notes_json,
            external_submission=model.external_submission_json,
            aggregate_metrics=model.aggregate_metrics_json,
            workload_results=model.workload_results_json,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _build_run_filters(self, query: RunQueryEntity) -> list:
        filters = []
        if query.status is not None:
            filters.append(RunModel.status == query.status.value)
        if query.environment is not None:
            filters.append(RunModel.environment == query.environment)
        if query.requested_by is not None:
            filters.append(RunModel.requested_by == query.requested_by)
        if query.saved_plan_id is not None:
            filters.append(RunModel.saved_plan_id == query.saved_plan_id)
        if query.test_plan_name_contains is not None:
            filters.append(
                RunModel.test_plan_name.ilike(f"%{query.test_plan_name_contains}%")
            )
        if query.created_after is not None:
            filters.append(RunModel.created_at >= query.created_after)
        if query.created_before is not None:
            filters.append(RunModel.created_at <= query.created_before)
        if query.is_rerun is not None:
            filters.append(RunModel.is_rerun == query.is_rerun)
        return filters


class SqlAlchemyTestPlanFolderRepository(
    SqlAlchemyRepository[TestPlanFolderModel],
    TestPlanFolderRepository,
):
    async def create(self, folder: TestPlanFolderEntity) -> TestPlanFolderEntity:
        model = TestPlanFolderModel(**folder.to_dict())
        self._session.add(model)
        await self._commit()
        await self._session.refresh(model)
        return TestPlanFolderEntity.from_model(model)

    async def get(self, folder_id: str) -> TestPlanFolderEntity:
        model = await self._session.get(TestPlanFolderModel, folder_id)
        if model is None:
            raise NotFoundError(f"folder not found: {folder_id}")
        return TestPlanFolderEntity.from_model(model)

    async def list(self) -> list[TestPlanFolderEntity]:
        rows = await self._session.execute(
            select(TestPlanFolderModel).order_by(TestPlanFolderModel.updated_at.desc())
        )
        return [TestPlanFolderEntity.from_model(item) for item in rows.scalars().all()]


class SqlAlchemySavedTestPlanRepository(
    SqlAlchemyRepository[SavedTestPlanModel],
    SavedTestPlanRepository,
):
    async def create(self, saved_plan: SavedTestPlanEntity) -> SavedTestPlanEntity:
        model = SavedTestPlanModel(
            id=saved_plan.id,
            folder_id=saved_plan.folder_id,
            owner_eid=saved_plan.owner_eid,
            owner_name=saved_plan.owner_name,
            name=saved_plan.name,
            description=saved_plan.description,
            is_starred=saved_plan.is_starred,
            plan_template_json=saved_plan.plan_template.to_dict(exclude_none=True),
            created_at=saved_plan.created_at,
            updated_at=saved_plan.updated_at,
        )
        self._session.add(model)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def get(self, plan_id: str) -> SavedTestPlanEntity:
        model = await self._session.get(SavedTestPlanModel, plan_id)
        if model is None:
            raise NotFoundError(f"saved test plan not found: {plan_id}")
        return self._to_entity(model)

    async def list(self) -> list[SavedTestPlanEntity]:
        rows = await self._session.execute(
            select(SavedTestPlanModel).order_by(SavedTestPlanModel.updated_at.desc())
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def list_by_folder(self, folder_id: str) -> list[SavedTestPlanEntity]:
        rows = await self._session.execute(
            select(SavedTestPlanModel)
            .where(SavedTestPlanModel.folder_id == folder_id)
            .order_by(SavedTestPlanModel.updated_at.desc())
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    async def move(self, plan_id: str, folder_id: str) -> SavedTestPlanEntity:
        model = await self._session.get(SavedTestPlanModel, plan_id)
        if model is None:
            raise NotFoundError(f"saved test plan not found: {plan_id}")
        model.folder_id = folder_id
        model.updated_at = datetime.now(UTC)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def set_starred(self, plan_id: str, starred: bool) -> SavedTestPlanEntity:
        model = await self._session.get(SavedTestPlanModel, plan_id)
        if model is None:
            raise NotFoundError(f"saved test plan not found: {plan_id}")
        model.is_starred = starred
        model.updated_at = datetime.now(UTC)
        await self._commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def list_starred(self) -> list[SavedTestPlanEntity]:
        rows = await self._session.execute(
            select(SavedTestPlanModel)
            .where(SavedTestPlanModel.is_starred.is_(True))
            .order_by(SavedTestPlanModel.updated_at.desc())
        )
        return [self._to_entity(item) for item in rows.scalars().all()]

    def _to_entity(self, model: SavedTestPlanModel) -> SavedTestPlanEntity:
        return SavedTestPlanEntity(
            id=model.id,
            folder_id=model.folder_id,
            owner_eid=model.owner_eid,
            owner_name=model.owner_name,
            name=model.name,
            description=model.description,
            is_starred=model.is_starred,
            plan_template=model.plan_template_json,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
