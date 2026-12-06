"""Turn-by-turn and voice-friendly navigation instruction generator."""

import math
from dataclasses import dataclass

from .graph import GraphEdge, GraphNode


@dataclass(frozen=True)
class NavigationStep:
    step_number: int
    floor_id: int
    floor_number: int
    floor_name: str
    direction_icon: str
    instruction_text: str
    voice_text: str
    distance_meters: float
    node_ids: tuple[int, ...]


def _classify_turn(prev_node: GraphNode, pivot_node: GraphNode, next_node: GraphNode) -> str:
    """Classify turn direction in SVG screen coordinates (+x right, +y down)."""
    dx1 = pivot_node.x - prev_node.x
    dy1 = pivot_node.y - prev_node.y
    dx2 = next_node.x - pivot_node.x
    dy2 = next_node.y - pivot_node.y

    mag1 = math.hypot(dx1, dy1)
    mag2 = math.hypot(dx2, dy2)
    if mag1 < 1e-6 or mag2 < 1e-6:
        return 'straight'

    dot = dx1 * dx2 + dy1 * dy2
    cross = dx1 * dy2 - dy1 * dx2
    angle_deg = math.degrees(math.atan2(cross, dot))

    if abs(angle_deg) <= 25.0:
        return 'straight'
    if 25.0 < angle_deg <= 65.0:
        return 'slight_right'
    if 65.0 < angle_deg <= 135.0:
        return 'right'
    if -65.0 <= angle_deg < -25.0:
        return 'slight_left'
    if -135.0 <= angle_deg < -65.0:
        return 'left'
    return 'u_turn'


_TURN_PHRASES = {
    'straight': 'Walk straight',
    'slight_right': 'Keep slightly right and walk',
    'right': 'Turn right and walk',
    'slight_left': 'Keep slightly left and walk',
    'left': 'Turn left and walk',
    'u_turn': 'Turn around and walk',
}


def _format_distance(meters: float) -> str:
    rounded = round(meters, 1)
    if rounded.is_integer():
        return f'{int(rounded)} m'
    return f'{rounded} m'


def _floor_transition_step(
    step_number: int,
    edge: GraphEdge,
    from_node: GraphNode,
    to_node: GraphNode,
) -> NavigationStep:
    going_up = to_node.floor_number > from_node.floor_number
    direction_word = 'up' if going_up else 'down'

    if edge.connection_type == 'ELEVATOR':
        icon = 'elevator_up' if going_up else 'elevator_down'
        action = f'Take {from_node.name} {direction_word} to Floor {to_node.floor_number} ({to_node.floor_name}).'
    elif edge.connection_type == 'RAMP':
        icon = 'ramp'
        action = (
            f'Use the accessible ramp ({from_node.name}) {direction_word} to '
            f'Floor {to_node.floor_number} ({to_node.floor_name}).'
        )
    else:
        icon = 'stairs'
        action = f'Take {from_node.name} {direction_word} to Floor {to_node.floor_number} ({to_node.floor_name}).'

    return NavigationStep(
        step_number=step_number,
        floor_id=to_node.floor_id,
        floor_number=to_node.floor_number,
        floor_name=to_node.floor_name,
        direction_icon=icon,
        instruction_text=action,
        voice_text=action,
        distance_meters=round(edge.distance_meters, 1),
        node_ids=(from_node.id, to_node.id),
    )


def generate_instructions(
    nodes: list[GraphNode],
    edges: list[GraphEdge],
) -> list[NavigationStep]:
    """Convert a node/edge path into coalesced, human-friendly turn-by-turn steps."""
    if not nodes:
        return []

    start_node = nodes[0]
    end_node = nodes[-1]

    if len(nodes) == 1 or not edges:
        text = f'You are already at {end_node.name} on Floor {end_node.floor_number} ({end_node.floor_name}).'
        return [
            NavigationStep(
                step_number=1,
                floor_id=end_node.floor_id,
                floor_number=end_node.floor_number,
                floor_name=end_node.floor_name,
                direction_icon='arrive',
                instruction_text=text,
                voice_text=text,
                distance_meters=0.0,
                node_ids=(start_node.id,),
            )
        ]

    steps: list[NavigationStep] = []
    step_num = 1

    # Buffer for coalescing consecutive same-floor straight edges
    seg_nodes: list[GraphNode] | None = None
    seg_distance = 0.0
    seg_turn = 'straight'

    def flush_walk_segment():
        nonlocal step_num, seg_nodes, seg_distance, seg_turn
        if not seg_nodes or len(seg_nodes) < 2:
            seg_nodes = None
            seg_distance = 0.0
            seg_turn = 'straight'
            return

        first = seg_nodes[0]
        last = seg_nodes[-1]
        phrase = _TURN_PHRASES.get(seg_turn, 'Walk straight')
        dist_str = _format_distance(seg_distance)
        text = f'{phrase} {dist_str} toward {last.name}.'
        steps.append(
            NavigationStep(
                step_number=step_num,
                floor_id=first.floor_id,
                floor_number=first.floor_number,
                floor_name=first.floor_name,
                direction_icon=seg_turn,
                instruction_text=text,
                voice_text=text,
                distance_meters=round(seg_distance, 1),
                node_ids=tuple(n.id for n in seg_nodes),
            )
        )
        step_num += 1
        seg_nodes = None
        seg_distance = 0.0
        seg_turn = 'straight'

    for idx, edge in enumerate(edges):
        from_node = nodes[idx]
        to_node = nodes[idx + 1]

        if edge.is_floor_transition:
            flush_walk_segment()
            steps.append(_floor_transition_step(step_num, edge, from_node, to_node))
            step_num += 1
            continue

        if seg_nodes is None:
            # Determine initial turn if continuing from a previous same-floor edge
            if idx > 0 and not edges[idx - 1].is_floor_transition:
                seg_turn = _classify_turn(nodes[idx - 1], from_node, to_node)
            else:
                seg_turn = 'straight'
            seg_nodes = [from_node, to_node]
            seg_distance = edge.distance_meters
        else:
            turn = _classify_turn(seg_nodes[-2], from_node, to_node)
            if turn == 'straight':
                seg_nodes.append(to_node)
                seg_distance += edge.distance_meters
            else:
                flush_walk_segment()
                seg_turn = turn
                seg_nodes = [from_node, to_node]
                seg_distance = edge.distance_meters

    flush_walk_segment()

    arrival_text = f'Arrive at {end_node.name} on Floor {end_node.floor_number} ({end_node.floor_name}).'
    steps.append(
        NavigationStep(
            step_number=step_num,
            floor_id=end_node.floor_id,
            floor_number=end_node.floor_number,
            floor_name=end_node.floor_name,
            direction_icon='arrive',
            instruction_text=arrival_text,
            voice_text=arrival_text,
            distance_meters=0.0,
            node_ids=(end_node.id,),
        )
    )
    return steps
