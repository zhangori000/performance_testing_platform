from __future__ import annotations

from fastapi import APIRouter

from perf_control_plane.api.routes.run_configuration_mapper import to_test_plan
from perf_control_plane.api.schemas.runs import RunResponse
from perf_control_plane.api.schemas.saved_test_plans import (
    MoveSavedTestPlanRequest,
    RunFromSavedPlanRequest,
    SavedTestPlanCreateAndRunRequest,
    SavedTestPlanCreateAndRunResponse,
    SavedTestPlanCreateRequest,
    SavedTestPlanDetailsResponse,
    SavedTestPlanResponse,
    TestPlanFolderCreateRequest,
    TestPlanFolderDetailsResponse,
    TestPlanFolderResponse,
)
from perf_control_plane.config.dependencies import DSavedTestPlanUseCase
from perf_control_plane.domain.entities.saved_test_plans import (
    SavedTestPlanEntity,
    TestPlanFolderEntity,
)

router = APIRouter(prefix="", tags=["saved-test-plans"])


@router.post("/plan-folders", response_model=TestPlanFolderResponse)
async def create_plan_folder(
    request: TestPlanFolderCreateRequest,
    use_case: DSavedTestPlanUseCase,
) -> TestPlanFolderResponse:
    folder = TestPlanFolderEntity(
        id="",
        name=request.name,
        owner_eid=request.owner_eid,
        owner_name=request.owner_name,
        description=request.description,
    )
    created = await use_case.create_plan_folder(folder)
    return TestPlanFolderResponse.model_validate(created)


@router.get("/plan-folders", response_model=list[TestPlanFolderResponse])
async def list_plan_folders(
    use_case: DSavedTestPlanUseCase,
) -> list[TestPlanFolderResponse]:
    folders = await use_case.list_plan_folders()
    return [TestPlanFolderResponse.model_validate(item) for item in folders]


@router.get("/plan-folders/{folder_id}", response_model=TestPlanFolderDetailsResponse)
async def get_plan_folder_details(
    folder_id: str,
    use_case: DSavedTestPlanUseCase,
) -> TestPlanFolderDetailsResponse:
    details = await use_case.get_plan_folder_details(folder_id)
    return TestPlanFolderDetailsResponse.model_validate(details)


@router.post("/saved-plans", response_model=SavedTestPlanResponse)
async def create_saved_plan(
    request: SavedTestPlanCreateRequest,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanResponse:
    saved_plan = SavedTestPlanEntity(
        id="",
        folder_id=request.folder_id,
        owner_eid=request.owner_eid,
        owner_name=request.owner_name,
        name=request.name,
        description=request.description,
        is_starred=request.is_starred,
        plan_template=to_test_plan(request.plan_template),
    )
    created = await use_case.create_saved_plan(saved_plan)
    return SavedTestPlanResponse.model_validate(created)


@router.post("/saved-plans/save-and-run", response_model=SavedTestPlanCreateAndRunResponse)
async def save_and_run_saved_plan(
    request: SavedTestPlanCreateAndRunRequest,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanCreateAndRunResponse:
    saved_plan = SavedTestPlanEntity(
        id="",
        folder_id=request.folder_id,
        owner_eid=request.owner_eid,
        owner_name=request.owner_name,
        name=request.name,
        description=request.description,
        is_starred=request.is_starred,
        plan_template=to_test_plan(request.plan_template),
    )
    created_plan, run = await use_case.save_and_run_saved_plan(
        saved_plan,
        requested_by=request.requested_by,
    )
    return SavedTestPlanCreateAndRunResponse(
        saved_plan=SavedTestPlanResponse.model_validate(created_plan),
        run=RunResponse.model_validate(run),
    )


@router.get("/saved-plans", response_model=list[SavedTestPlanResponse])
async def list_saved_plans(
    use_case: DSavedTestPlanUseCase,
    folder_id: str | None = None,
) -> list[SavedTestPlanResponse]:
    saved_plans = (
        await use_case.list_saved_plans_by_folder(folder_id)
        if folder_id is not None
        else await use_case.list_saved_plans()
    )
    return [SavedTestPlanResponse.model_validate(item) for item in saved_plans]


@router.get("/saved-plans/starred", response_model=list[SavedTestPlanResponse])
async def list_starred_saved_plans(
    use_case: DSavedTestPlanUseCase,
) -> list[SavedTestPlanResponse]:
    saved_plans = await use_case.list_starred_saved_plans()
    return [SavedTestPlanResponse.model_validate(item) for item in saved_plans]


@router.get("/saved-plans/{plan_id}", response_model=SavedTestPlanDetailsResponse)
async def get_saved_plan_details(
    plan_id: str,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanDetailsResponse:
    details = await use_case.get_saved_plan_details(plan_id)
    return SavedTestPlanDetailsResponse.model_validate(details)


@router.post("/saved-plans/{plan_id}/run", response_model=RunResponse)
async def run_saved_plan(
    plan_id: str,
    request: RunFromSavedPlanRequest,
    use_case: DSavedTestPlanUseCase,
) -> RunResponse:
    run = await use_case.submit_run_from_saved_plan(
        plan_id,
        requested_by=request.requested_by,
        test_plan_override=(
            to_test_plan(request.test_plan_override)
            if request.test_plan_override is not None
            else None
        ),
    )
    return RunResponse.model_validate(run)


@router.post("/saved-plans/{plan_id}/move", response_model=SavedTestPlanResponse)
async def move_saved_plan(
    plan_id: str,
    request: MoveSavedTestPlanRequest,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanResponse:
    saved_plan = await use_case.move_saved_plan(plan_id, folder_id=request.folder_id)
    return SavedTestPlanResponse.model_validate(saved_plan)


@router.post("/saved-plans/{plan_id}/star", response_model=SavedTestPlanResponse)
async def star_saved_plan(
    plan_id: str,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanResponse:
    saved_plan = await use_case.set_saved_plan_starred(plan_id, starred=True)
    return SavedTestPlanResponse.model_validate(saved_plan)


@router.post("/saved-plans/{plan_id}/unstar", response_model=SavedTestPlanResponse)
async def unstar_saved_plan(
    plan_id: str,
    use_case: DSavedTestPlanUseCase,
) -> SavedTestPlanResponse:
    saved_plan = await use_case.set_saved_plan_starred(plan_id, starred=False)
    return SavedTestPlanResponse.model_validate(saved_plan)
