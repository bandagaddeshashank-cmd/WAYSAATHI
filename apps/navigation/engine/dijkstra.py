"""Dijkstra shortest-path navigation engine with accessibility & emergency modes."""

import heapq
from dataclasses import dataclass

from apps.hospital.models import Department, Hospital

from .exceptions import (
    EmergencyDepartmentNotConfiguredError,
    InvalidLocationError,
    NoAccessibleRouteError,
    RouteNotFoundError,
)
from .graph import GraphEdge, GraphNode, HospitalGraph, build_hospital_graph
from .instructions import NavigationStep, generate_instructions

EMERGENCY_SAFETY_NOTICE = (
    'Emergency navigation assists indoor wayfinding only and does not replace official '
    'hospital emergency procedures, signage, or medical staff instructions.'
)
DEMO_DATA_NOTICE = (
    'Demonstration layout data is currently active. Verify physical signage before clinical use.'
)

NORMAL_WALK_SPEED_MPS = 1.2
WHEELCHAIR_SPEED_MPS = 0.9


@dataclass(frozen=True)
class RouteResult:
    hospital_id: int
    hospital_name: str
    data_status: str
    mode: str
    wheelchair: bool
    emergency: bool
    start_node: GraphNode
    end_node: GraphNode
    nodes: tuple[GraphNode, ...]
    edges: tuple[GraphEdge, ...]
    total_distance_meters: float
    estimated_time_seconds: int
    floors_traversed: tuple[int, ...]
    instructions: tuple[NavigationStep, ...]
    safety_notice: str | None = None


def _edge_weight(edge: GraphEdge, target_node: GraphNode, wheelchair: bool) -> float | None:
    """Return effective routing weight for an edge, or None if excluded by constraints."""
    if wheelchair:
        if edge.connection_type == 'STAIRS':
            return None
        if not edge.is_wheelchair_accessible or not target_node.is_wheelchair_accessible:
            return None
        # Slight preference for accessible ramps & elevators while preserving true distance reporting
        if edge.connection_type == 'RAMP':
            return edge.distance_meters
        if edge.connection_type == 'ELEVATOR':
            return edge.distance_meters + (edge.transition_time_sec * 0.1)
        return edge.distance_meters

    # Normal mode: physical distance plus minor comfort penalty for vertical waits
    return edge.distance_meters + (edge.transition_time_sec * 0.2)


def _run_dijkstra(
    graph: HospitalGraph,
    start_id: int,
    end_id: int,
    wheelchair: bool,
) -> tuple[list[GraphNode], list[GraphEdge]] | None:
    """Execute Dijkstra's algorithm and return reconstructed (nodes, edges) or None."""
    if start_id == end_id:
        return [graph.nodes[start_id]], []

    dist: dict[int, float] = {start_id: 0.0}
    prev_node: dict[int, int] = {}
    prev_edge: dict[int, GraphEdge] = {}
    heap: list[tuple[float, int]] = [(0.0, start_id)]

    while heap:
        current_cost, node_id = heapq.heappop(heap)
        if current_cost > dist.get(node_id, float('inf')):
            continue
        if node_id == end_id:
            break

        for edge in graph.adjacency.get(node_id, ()):
            target_node = graph.nodes[edge.target_id]
            weight = _edge_weight(edge, target_node, wheelchair=wheelchair)
            if weight is None:
                continue

            candidate_cost = current_cost + weight
            if candidate_cost < dist.get(edge.target_id, float('inf')):
                dist[edge.target_id] = candidate_cost
                prev_node[edge.target_id] = node_id
                prev_edge[edge.target_id] = edge
                heapq.heappush(heap, (candidate_cost, edge.target_id))

    if end_id not in prev_node:
        return None

    path_nodes: list[GraphNode] = []
    path_edges: list[GraphEdge] = []
    cursor = end_id
    while cursor != start_id:
        path_nodes.append(graph.nodes[cursor])
        path_edges.append(prev_edge[cursor])
        cursor = prev_node[cursor]
    path_nodes.append(graph.nodes[start_id])

    path_nodes.reverse()
    path_edges.reverse()
    return path_nodes, path_edges


def find_shortest_path(
    graph: HospitalGraph,
    start_id: int,
    end_id: int,
    wheelchair: bool = False,
    emergency: bool = False,
) -> RouteResult:
    """Compute shortest path on a HospitalGraph for normal, wheelchair, or emergency routing."""
    if start_id not in graph.nodes:
        raise InvalidLocationError(f'Start location id={start_id} is not active in this hospital.')
    if end_id not in graph.nodes:
        raise InvalidLocationError(f'Destination location id={end_id} is not active in this hospital.')

    start_node = graph.nodes[start_id]
    end_node = graph.nodes[end_id]

    if wheelchair:
        if not start_node.is_wheelchair_accessible:
            raise NoAccessibleRouteError(
                f'Starting location "{start_node.name}" is not marked wheelchair accessible.'
            )
        if not end_node.is_wheelchair_accessible:
            raise NoAccessibleRouteError(
                f'Destination "{end_node.name}" is not marked wheelchair accessible.'
            )

    reconstructed = _run_dijkstra(graph, start_id, end_id, wheelchair=wheelchair)
    if reconstructed is None:
        if wheelchair:
            normal_exists = _run_dijkstra(graph, start_id, end_id, wheelchair=False) is not None
            if normal_exists:
                raise NoAccessibleRouteError(
                    f'No wheelchair-accessible route exists from "{start_node.name}" to "{end_node.name}".'
                )
        raise RouteNotFoundError(
            f'No route exists between "{start_node.name}" and "{end_node.name}".'
        )

    path_nodes, path_edges = reconstructed
    total_distance = round(sum(e.distance_meters for e in path_edges), 1)
    speed = WHEELCHAIR_SPEED_MPS if wheelchair else NORMAL_WALK_SPEED_MPS
    walk_seconds = total_distance / speed
    transition_seconds = sum(e.transition_time_sec for e in path_edges)
    estimated_time_seconds = int(round(walk_seconds + transition_seconds))

    floors_seen: list[int] = []
    for node in path_nodes:
        if not floors_seen or floors_seen[-1] != node.floor_number:
            floors_seen.append(node.floor_number)

    instructions = tuple(generate_instructions(path_nodes, path_edges))

    if emergency:
        mode = 'EMERGENCY_WHEELCHAIR' if wheelchair else 'EMERGENCY'
        notice = EMERGENCY_SAFETY_NOTICE
    elif wheelchair:
        mode = 'WHEELCHAIR'
        notice = DEMO_DATA_NOTICE if graph.data_status == Hospital.DataStatus.DEMO else None
    else:
        mode = 'NORMAL'
        notice = DEMO_DATA_NOTICE if graph.data_status == Hospital.DataStatus.DEMO else None

    return RouteResult(
        hospital_id=graph.hospital_id,
        hospital_name=graph.hospital_name,
        data_status=graph.data_status,
        mode=mode,
        wheelchair=wheelchair,
        emergency=emergency,
        start_node=start_node,
        end_node=end_node,
        nodes=tuple(path_nodes),
        edges=tuple(path_edges),
        total_distance_meters=total_distance,
        estimated_time_seconds=estimated_time_seconds,
        floors_traversed=tuple(floors_seen),
        instructions=instructions,
        safety_notice=notice,
    )


def find_emergency_route(
    hospital_id: int,
    start_id: int,
    wheelchair: bool = False,
) -> RouteResult:
    """Resolve the hospital's emergency department location and compute an emergency route."""
    try:
        hospital = Hospital.objects.select_related('emergency_department').get(
            pk=hospital_id,
            is_active=True,
        )
    except Hospital.DoesNotExist as exc:
        raise InvalidLocationError(f'Active hospital with id={hospital_id} was not found.') from exc

    emergency_dept = hospital.emergency_department
    if not emergency_dept or not emergency_dept.is_active:
        emergency_dept = (
            Department.objects.filter(
                hospital_id=hospital.pk,
                is_emergency=True,
                is_active=True,
                primary_location__isnull=False,
            )
            .order_by('id')
            .first()
        )

    if not emergency_dept or not emergency_dept.primary_location_id:
        raise EmergencyDepartmentNotConfiguredError(
            'No active Emergency Department location is configured for this hospital.'
        )

    graph = build_hospital_graph(hospital.pk)
    return find_shortest_path(
        graph,
        start_id=start_id,
        end_id=emergency_dept.primary_location_id,
        wheelchair=wheelchair,
        emergency=True,
    )
