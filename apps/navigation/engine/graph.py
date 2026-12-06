"""Graph representation and loader decoupling DB queries from pathfinding."""

from dataclasses import dataclass

from apps.hospital.models import Connection, Hospital, Location

from .exceptions import InvalidLocationError


@dataclass(frozen=True)
class GraphNode:
    id: int
    code: str
    name: str
    floor_id: int
    floor_number: int
    floor_name: str
    node_type: str
    x: float
    y: float
    is_wheelchair_accessible: bool
    qr_token: str


@dataclass(frozen=True)
class GraphEdge:
    id: int
    source_id: int
    target_id: int
    distance_meters: float
    connection_type: str
    is_wheelchair_accessible: bool
    is_floor_transition: bool
    transition_time_sec: int


@dataclass(frozen=True)
class HospitalGraph:
    hospital_id: int
    hospital_name: str
    hospital_code: str
    data_status: str
    nodes: dict[int, GraphNode]
    adjacency: dict[int, tuple[GraphEdge, ...]]


def build_hospital_graph(hospital_id: int) -> HospitalGraph:
    """Load active locations and connections for a hospital into an adjacency graph."""
    try:
        hospital = Hospital.objects.get(pk=hospital_id, is_active=True)
    except Hospital.DoesNotExist as exc:
        raise InvalidLocationError(f'Active hospital with id={hospital_id} was not found.') from exc

    locations_qs = (
        Location.objects.filter(
            hospital_id=hospital.pk,
            is_active=True,
            floor__is_active=True,
        )
        .select_related('floor')
        .order_by('floor__floor_number', 'id')
    )

    nodes: dict[int, GraphNode] = {}
    adj_lists: dict[int, list[GraphEdge]] = {}

    for loc in locations_qs:
        node = GraphNode(
            id=loc.pk,
            code=loc.code,
            name=loc.name,
            floor_id=loc.floor_id,
            floor_number=loc.floor.floor_number,
            floor_name=loc.floor.name,
            node_type=loc.node_type,
            x=loc.x,
            y=loc.y,
            is_wheelchair_accessible=loc.is_wheelchair_accessible,
            qr_token=loc.qr_token,
        )
        nodes[node.id] = node
        adj_lists[node.id] = []

    connections_qs = Connection.objects.filter(
        hospital_id=hospital.pk,
        is_active=True,
        source_id__in=nodes.keys(),
        destination_id__in=nodes.keys(),
    ).order_by('id')

    for conn in connections_qs:
        forward_edge = GraphEdge(
            id=conn.pk,
            source_id=conn.source_id,
            target_id=conn.destination_id,
            distance_meters=conn.distance_meters,
            connection_type=conn.connection_type,
            is_wheelchair_accessible=conn.is_wheelchair_accessible,
            is_floor_transition=conn.is_floor_transition,
            transition_time_sec=conn.transition_time_sec,
        )
        adj_lists[conn.source_id].append(forward_edge)

        if conn.is_bidirectional:
            reverse_edge = GraphEdge(
                id=conn.pk,
                source_id=conn.destination_id,
                target_id=conn.source_id,
                distance_meters=conn.distance_meters,
                connection_type=conn.connection_type,
                is_wheelchair_accessible=conn.is_wheelchair_accessible,
                is_floor_transition=conn.is_floor_transition,
                transition_time_sec=conn.transition_time_sec,
            )
            adj_lists[conn.destination_id].append(reverse_edge)

    frozen_adjacency = {node_id: tuple(edges) for node_id, edges in adj_lists.items()}

    return HospitalGraph(
        hospital_id=hospital.pk,
        hospital_name=hospital.name,
        hospital_code=hospital.code,
        data_status=hospital.data_status,
        nodes=nodes,
        adjacency=frozen_adjacency,
    )
