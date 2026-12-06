"""Graph connectivity and wheelchair accessibility health analyzer."""

from collections import deque

from apps.hospital.models import Department, Hospital, Location
from apps.navigation.engine import (
    NoAccessibleRouteError,
    RouteNotFoundError,
    build_hospital_graph,
    find_shortest_path,
)


def _reachable_set(graph, start_id: int, wheelchair: bool) -> set[int]:
    visited = {start_id}
    queue = deque([start_id])
    while queue:
        curr = queue.popleft()
        for edge in graph.adjacency.get(curr, ()):
            target = graph.nodes[edge.target_id]
            if wheelchair and (
                edge.connection_type == 'STAIRS'
                or not edge.is_wheelchair_accessible
                or not target.is_wheelchair_accessible
            ):
                continue
            if edge.target_id not in visited:
                visited.add(edge.target_id)
                queue.append(edge.target_id)
    return visited


def analyze_graph_health(hospital: Hospital) -> dict:
    """Inspect hospital layout for isolated nodes, unmapped departments, and wheelchair gaps."""
    graph = build_hospital_graph(hospital.pk)
    departments = list(
        Department.objects.filter(hospital=hospital, is_active=True).select_related('primary_location')
    )

    entrances = [
        n for n in graph.nodes.values() if n.node_type == Location.NodeType.ENTRANCE
    ]
    anchor = entrances[0] if entrances else next(iter(graph.nodes.values()), None)

    isolated_nodes = []
    wheelchair_unreachable_departments = []
    normal_unreachable_departments = []
    unmapped_departments = []

    if anchor:
        normal_reached = _reachable_set(graph, anchor.id, wheelchair=False)
        wc_reached = (
            _reachable_set(graph, anchor.id, wheelchair=True)
            if anchor.is_wheelchair_accessible
            else set()
        )
    else:
        normal_reached = set()
        wc_reached = set()

    for node in graph.nodes.values():
        if not graph.adjacency.get(node.id):
            isolated_nodes.append({'id': node.id, 'code': node.code, 'name': node.name})
        elif anchor and node.id not in normal_reached:
            isolated_nodes.append({'id': node.id, 'code': node.code, 'name': node.name})

    for dept in departments:
        if not dept.primary_location_id or not dept.primary_location.is_active:
            unmapped_departments.append({'id': dept.id, 'name': dept.name, 'code': dept.code})
            continue
        if anchor:
            loc_id = dept.primary_location_id
            if loc_id not in normal_reached:
                normal_unreachable_departments.append(
                    {'id': dept.id, 'name': dept.name, 'location_code': dept.primary_location.code}
                )
            if loc_id not in wc_reached:
                try:
                    find_shortest_path(graph, anchor.id, loc_id, wheelchair=True)
                except (NoAccessibleRouteError, RouteNotFoundError):
                    wheelchair_unreachable_departments.append(
                        {'id': dept.id, 'name': dept.name, 'location_code': dept.primary_location.code}
                    )

    has_emergency = bool(
        hospital.emergency_department_id
        and hospital.emergency_department.is_active
        and hospital.emergency_department.primary_location_id
    )

    issues_count = (
        len(isolated_nodes)
        + len(unmapped_departments)
        + len(normal_unreachable_departments)
        + len(wheelchair_unreachable_departments)
        + (0 if has_emergency else 1)
    )

    return {
        'hospital_id': hospital.pk,
        'data_status': hospital.data_status,
        'anchor_location': anchor.code if anchor else None,
        'total_active_nodes': len(graph.nodes),
        'total_active_departments': len(departments),
        'has_emergency_department': has_emergency,
        'isolated_nodes': isolated_nodes,
        'unmapped_departments': unmapped_departments,
        'normal_unreachable_departments': normal_unreachable_departments,
        'wheelchair_unreachable_departments': wheelchair_unreachable_departments,
        'healthy': issues_count == 0,
        'issues_count': issues_count,
    }
