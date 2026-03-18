"""
Vehicle data provider — abstraction layer for vehicle data access.

Currently reads from a local JSON file. To swap in an API (KBB, Edmunds, etc.),
implement a new class that conforms to the VehicleProvider interface and replace
the default provider in get_provider().

Each provider must implement:
  - list_vehicles() -> list[dict]
  - get_vehicle(vehicle_id: str) -> dict | None
  - search_vehicles(make=None, model=None, year_min=None, year_max=None) -> list[dict]
"""

import json
import os
from abc import ABC, abstractmethod
from typing import Optional


class VehicleProvider(ABC):
    """Interface for vehicle data sources."""

    @abstractmethod
    def list_vehicles(self) -> list[dict]:
        ...

    @abstractmethod
    def get_vehicle(self, vehicle_id: str) -> Optional[dict]:
        ...

    @abstractmethod
    def search_vehicles(
        self,
        make: Optional[str] = None,
        model: Optional[str] = None,
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
    ) -> list[dict]:
        ...


class JSONFileProvider(VehicleProvider):
    """Reads vehicle data from a local JSON file."""

    def __init__(self, path: Optional[str] = None):
        if path is None:
            path = os.path.join(os.path.dirname(__file__), "vehicles.json")
        with open(path) as f:
            data = json.load(f)
        self._vehicles = {v["id"]: v for v in data["vehicles"]}

    def list_vehicles(self) -> list[dict]:
        return list(self._vehicles.values())

    def get_vehicle(self, vehicle_id: str) -> Optional[dict]:
        return self._vehicles.get(vehicle_id)

    def search_vehicles(
        self,
        make: Optional[str] = None,
        model: Optional[str] = None,
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
    ) -> list[dict]:
        results = self.list_vehicles()
        if make:
            results = [v for v in results if make.lower() in v["make"].lower()]
        if model:
            results = [v for v in results if model.lower() in v["model"].lower()]
        if year_min or year_max:
            def _in_range(v):
                yr = v["yearRange"]
                parts = yr.replace(" ", "").split("-")
                lo = int(parts[0])
                hi = int(parts[-1])
                if year_min and hi < year_min:
                    return False
                if year_max and lo > year_max:
                    return False
                return True
            results = [v for v in results if _in_range(v)]
        return results


# --- Future: API-backed provider ---
# class EdmundsProvider(VehicleProvider):
#     def __init__(self, api_key: str):
#         self.api_key = api_key
#     def list_vehicles(self): ...
#     def get_vehicle(self, vehicle_id): ...
#     def search_vehicles(self, **kwargs): ...


def get_provider(**kwargs) -> VehicleProvider:
    """Factory function. Change this to swap data sources."""
    return JSONFileProvider(**kwargs)
