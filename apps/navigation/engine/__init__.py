"""Pure-Python indoor navigation engine package."""

from .dijkstra import RouteResult, find_emergency_route, find_shortest_path
from .exceptions import (
    EmergencyDepartmentNotConfiguredError,
    InvalidLocationError,
    NavigationError,
    NoAccessibleRouteError,
    RouteNotFoundError,
)
from .graph import GraphEdge, GraphNode, HospitalGraph, build_hospital_graph
from .instructions import NavigationStep

__all__ = [
    'EmergencyDepartmentNotConfiguredError',
    'GraphEdge',
    'GraphNode',
    'HospitalGraph',
    'InvalidLocationError',
    'NavigationError',
    'NavigationStep',
    'NoAccessibleRouteError',
    'RouteNotFoundError',
    'RouteResult',
    'build_hospital_graph',
    'find_emergency_route',
    'find_shortest_path',
]
