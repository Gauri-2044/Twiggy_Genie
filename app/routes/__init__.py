from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from fastapi import APIRouter

_ROUTE_FILES = {
    "auth": "auth.routes.py",
    "profiles": "profiles.routes.py",
    "restaurants": "restaurants.routes.py",
    "dishes": "dishes.routes.py",
    "carts": "carts.routes.py",
    "orders": "orders.routes.py",
    "favorites": "favorites.routes.py",
    "agents": "agents.routes.py",
    "eval": "eval.routes.py",
}


def load_router(module_name: str) -> APIRouter:
    route_file = _ROUTE_FILES.get(module_name)
    if route_file is None:
        raise ValueError(f"Unknown route module: {module_name}")

    route_path = Path(__file__).with_name(route_file)
    loaded_module_name = f"{__name__}._{module_name}_routes"
    spec = spec_from_file_location(loaded_module_name, route_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load route module: {route_path}")

    module = module_from_spec(spec)
    sys.modules[loaded_module_name] = module
    spec.loader.exec_module(module)

    router = getattr(module, "router", None)
    if not isinstance(router, APIRouter):
        raise TypeError(f"Route module has no APIRouter: {route_path}")
    return router