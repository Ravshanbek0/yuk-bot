from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.errors import error_responses
from apps.core.params import parse_query
from apps.geo.serializers import LocationQuerySerializer, LocationSuggestionSerializer
from apps.geo.services.search import suggest_locations


class LocationListView(APIView):
    """Autocomplete: places whose name or any alias starts a word with the query."""

    @extend_schema(
        operation_id="locations_list",
        tags=["locations"],
        parameters=[LocationQuerySerializer],
        responses={200: LocationSuggestionSerializer(many=True), **error_responses(400, 429)},
    )
    def get(self, request: Request) -> Response:
        query = parse_query(LocationQuerySerializer, request)
        suggestions = suggest_locations(query.get("q", ""), query["limit"])
        data = [
            {**LocationSuggestionSerializer(s.location).data, "matched_alias": s.matched_alias}
            for s in suggestions
        ]
        return Response(data)
