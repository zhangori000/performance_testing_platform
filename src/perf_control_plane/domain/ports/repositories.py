from __future__ import annotations

from abc import ABC, abstractmethod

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


class EndpointRepository(ABC):
    @abstractmethod
    async def create(self, endpoint: EndpointEntity) -> EndpointEntity:
        raise NotImplementedError

    @abstractmethod
    async def get(self, endpoint_id: str) -> EndpointEntity:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[EndpointEntity]:
        raise NotImplementedError


class ScenarioRepository(ABC):
    @abstractmethod
    async def create(self, scenario: ScenarioEntity) -> ScenarioEntity:
        raise NotImplementedError

    @abstractmethod
    async def get(self, scenario_id: str) -> ScenarioEntity:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[ScenarioEntity]:
        raise NotImplementedError

    @abstractmethod
    async def set_starred(self, scenario_id: str, starred: bool) -> ScenarioEntity:
        raise NotImplementedError

    @abstractmethod
    async def list_starred(self) -> list[ScenarioEntity]:
        raise NotImplementedError


class RunRepository(ABC):
    @abstractmethod
    async def create(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        raise NotImplementedError

    @abstractmethod
    async def update(self, run: PerfTestRunEntity) -> PerfTestRunEntity:
        raise NotImplementedError

    @abstractmethod
    async def get(self, run_id: str) -> PerfTestRunEntity:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[PerfTestRunEntity]:
        raise NotImplementedError

    @abstractmethod
    async def list_recent(self, limit: int) -> list[PerfTestRunEntity]:
        raise NotImplementedError

    @abstractmethod
    async def list_recent_by_saved_plan(
        self,
        saved_plan_id: str,
        limit: int,
    ) -> list[PerfTestRunEntity]:
        raise NotImplementedError

    @abstractmethod
    async def query(self, query: RunQueryEntity) -> RunQueryResultEntity:
        raise NotImplementedError


class TestPlanFolderRepository(ABC):
    @abstractmethod
    async def create(self, folder: TestPlanFolderEntity) -> TestPlanFolderEntity:
        raise NotImplementedError

    @abstractmethod
    async def get(self, folder_id: str) -> TestPlanFolderEntity:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[TestPlanFolderEntity]:
        raise NotImplementedError


class SavedTestPlanRepository(ABC):
    @abstractmethod
    async def create(self, saved_plan: SavedTestPlanEntity) -> SavedTestPlanEntity:
        raise NotImplementedError

    @abstractmethod
    async def get(self, plan_id: str) -> SavedTestPlanEntity:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[SavedTestPlanEntity]:
        raise NotImplementedError

    @abstractmethod
    async def list_by_folder(self, folder_id: str) -> list[SavedTestPlanEntity]:
        raise NotImplementedError

    @abstractmethod
    async def move(self, plan_id: str, folder_id: str) -> SavedTestPlanEntity:
        raise NotImplementedError

    @abstractmethod
    async def set_starred(self, plan_id: str, starred: bool) -> SavedTestPlanEntity:
        raise NotImplementedError

    @abstractmethod
    async def list_starred(self) -> list[SavedTestPlanEntity]:
        raise NotImplementedError
