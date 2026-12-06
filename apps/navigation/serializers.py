from rest_framework import serializers

from apps.navigation.engine import RouteResult


class RouteRequestSerializer(serializers.Serializer):
    hospital_id = serializers.IntegerField(min_value=1)
    start_location_id = serializers.IntegerField(min_value=1)
    destination_department_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    destination_location_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    wheelchair = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if not attrs.get('destination_department_id') and not attrs.get('destination_location_id'):
            raise serializers.ValidationError(
                'Provide either destination_department_id or destination_location_id.'
            )
        return attrs


class EmergencyRouteRequestSerializer(serializers.Serializer):
    hospital_id = serializers.IntegerField(min_value=1)
    start_location_id = serializers.IntegerField(min_value=1)
    wheelchair = serializers.BooleanField(default=False)


def _node_to_dict(node) -> dict:
    return {
        'id': node.id,
        'code': node.code,
        'name': node.name,
        'floor_id': node.floor_id,
        'floor_number': node.floor_number,
        'floor_name': node.floor_name,
        'node_type': node.node_type,
        'x': node.x,
        'y': node.y,
        'is_wheelchair_accessible': node.is_wheelchair_accessible,
        'qr_token': node.qr_token,
    }


def _edge_to_dict(edge) -> dict:
    return {
        'id': edge.id,
        'source_id': edge.source_id,
        'target_id': edge.target_id,
        'distance_meters': edge.distance_meters,
        'connection_type': edge.connection_type,
        'is_wheelchair_accessible': edge.is_wheelchair_accessible,
        'is_floor_transition': edge.is_floor_transition,
    }


def _group_segments_by_floor(nodes) -> list[dict]:
    segments = []
    current = None
    for node in nodes:
        if current is None or current['floor_id'] != node.floor_id:
            current = {
                'floor_id': node.floor_id,
                'floor_number': node.floor_number,
                'floor_name': node.floor_name,
                'node_ids': [node.id],
                'points': [[node.x, node.y]],
            }
            segments.append(current)
        else:
            current['node_ids'].append(node.id)
            current['points'].append([node.x, node.y])
    return segments


def serialize_route_result(result: RouteResult, destination_department=None) -> dict:
    """Serialize a pure-Python RouteResult into the API JSON contract."""
    payload = {
        'hospital_id': result.hospital_id,
        'hospital_name': result.hospital_name,
        'data_status': result.data_status,
        'mode': result.mode,
        'wheelchair': result.wheelchair,
        'emergency': result.emergency,
        'start_location': _node_to_dict(result.start_node),
        'destination_location': _node_to_dict(result.end_node),
        'destination_department': (
            {
                'id': destination_department.pk,
                'name': destination_department.name,
                'code': destination_department.code,
                'category': destination_department.category,
                'is_emergency': destination_department.is_emergency,
            }
            if destination_department
            else None
        ),
        'total_distance_meters': result.total_distance_meters,
        'estimated_time_seconds': result.estimated_time_seconds,
        'floors_traversed': list(result.floors_traversed),
        'safety_notice': result.safety_notice,
        'path_nodes': [_node_to_dict(n) for n in result.nodes],
        'path_edges': [_edge_to_dict(e) for e in result.edges],
        'segments_by_floor': _group_segments_by_floor(result.nodes),
        'instructions': [
            {
                'step_number': step.step_number,
                'floor_id': step.floor_id,
                'floor_number': step.floor_number,
                'floor_name': step.floor_name,
                'direction_icon': step.direction_icon,
                'instruction_text': step.instruction_text,
                'voice_text': step.voice_text,
                'distance_meters': step.distance_meters,
                'node_ids': list(step.node_ids),
            }
            for step in result.instructions
        ],
    }
    return payload
