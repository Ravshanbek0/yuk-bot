from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from cargo.models import CargoListing
from cargo.serializers import CargoListingSerializer
from cargo.constants import normalize_region
from cargo.views import fuzzy_search
from accounts.models import UserProfile
from .models import SearchQuery
from .ai_parser import parse_search_query


class AISearchView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        text = request.data.get("text", "").strip()
        source = request.data.get("source", "web")

        if not text:
            return Response(
                {"error": "Qidiruv matni bo'sh bo'lishi mumkin emas"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        filters = parse_search_query(text)

        qs = CargoListing.objects.filter(is_active=True).select_related("source_group")

        if filters.get("origin_region"):
            origin = normalize_region(filters["origin_region"])
            qs = qs.filter(origin_region__icontains=origin)

        if filters.get("destination_region"):
            dest = normalize_region(filters["destination_region"])
            qs = qs.filter(destination_region__icontains=dest)

        if filters.get("cargo_type"):
            qs = qs.filter(cargo_type__icontains=filters["cargo_type"])

        if filters.get("vehicle_type"):
            qs = qs.filter(vehicle_type__icontains=filters["vehicle_type"])

        if filters.get("min_weight"):
            qs = qs.filter(cargo_weight_kg__gte=int(filters["min_weight"] * 0.8))

        if filters.get("max_weight"):
            qs = qs.filter(cargo_weight_kg__lte=int(filters["max_weight"] * 1.2))

        if qs.count() == 0:
            qs = fuzzy_search(text)
        else:
            qs = qs.order_by("-posted_at")

        qs = qs[:50]
        results = CargoListingSerializer(qs, many=True).data

        # Qidiruv tarixiga log yozish
        try:
            profile_id = request.auth.get("user_profile_id")
            profile = UserProfile.objects.get(id=profile_id)
        except Exception:
            profile = None

        SearchQuery.objects.create(
            user=profile,
            query_text=text,
            parsed_filters=filters,
            results_count=len(results),
            source=source,
        )

        return Response({
            "parsed_filters": filters,
            "results_count": len(results),
            "results": results,
        })
