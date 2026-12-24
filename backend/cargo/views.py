from datetime import timedelta
from django.db.models import Q, Count
from django.conf import settings
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import CargoListing, SourceGroup
from .serializers import CargoListingSerializer, CargoListingCreateSerializer, SourceGroupSerializer
from .constants import normalize_region, normalize_vehicle
from .dedup import content_hash, listing_key


# Matn-hash dedup oynasi: shuncha soat ichida bir xil e'lon takror saqlanmaydi
DEDUP_WINDOW_HOURS = 48

# Filter ro'yxatlarida ko'rsatilmaydigan yaroqsiz qiymatlar
INVALID_FILTER_VALUES = {"null", "none", "-", "noma'lum", "не указано", "n/a"}


def clean_distinct(rows, field):
    """
    Count bo'yicha tartiblangan qatorlardan toza ro'yxat yasaydi.
    Katta/kichik harf dublikatlarini birlashtiradi (eng ko'p uchragan variant qoladi).
    """
    seen_lower = set()
    result = []
    for row in rows:
        name = (row[field] or "").strip()
        if not name:
            continue
        low = name.lower()
        if low in INVALID_FILTER_VALUES or low in seen_lower:
            continue
        seen_lower.add(low)
        result.append(name)
    return result


def fuzzy_search(search_text: str):
    """
    "Yaqin natijalar" qidiruvi.
    PostgreSQL'da pg_trgm trigram similarity, SQLite'da oddiy icontains fallback.
    """
    base = CargoListing.objects.filter(is_active=True)
    if not search_text:
        return base.order_by("-posted_at")

    if getattr(settings, "USE_POSTGRES", False):
        from django.contrib.postgres.search import TrigramSimilarity
        return (
            base.annotate(similarity=TrigramSimilarity("raw_text", search_text))
            .filter(similarity__gt=0.1)
            .order_by("-similarity", "-posted_at")
        )

    # SQLite fallback: har bir so'z bo'yicha icontains
    q = Q()
    for word in search_text.split():
        if len(word) >= 3:
            q |= Q(raw_text__icontains=word)
    if not q:
        return base.none()
    return base.filter(q).order_by("-posted_at")


class CargoSearchView(generics.ListAPIView):
    serializer_class = CargoListingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = CargoListing.objects.filter(is_active=True).select_related("source_group")
        params = self.request.query_params

        origin = params.get("origin", "").strip()
        destination = params.get("destination", "").strip()
        cargo_type = params.get("cargo_type", "").strip()
        vehicle_type = params.get("vehicle_type", "").strip()
        min_weight = params.get("min_weight")
        max_weight = params.get("max_weight")

        if origin:
            origin_normalized = normalize_region(origin)
            qs = qs.filter(
                Q(origin_region__icontains=origin) | Q(origin_region__icontains=origin_normalized)
            )

        if destination:
            dest_normalized = normalize_region(destination)
            qs = qs.filter(
                Q(destination_region__icontains=destination) | Q(destination_region__icontains=dest_normalized)
            )

        if cargo_type:
            qs = qs.filter(cargo_type__icontains=cargo_type)

        # Mashina turi: mos YOKI aniqlanmagan (haydovchini natijasiz qoldirmaslik uchun)
        if vehicle_type:
            qs = qs.filter(
                Q(vehicle_type__icontains=vehicle_type)
                | Q(vehicle_type__isnull=True)
                | Q(vehicle_type="")
            )

        # Og'irlik: haydovchi mashinasi sig'imiga mos yuklar.
        # Og'irligi noma'lum yuklar ham ko'rsatiladi (haydovchi o'zi qaror qiladi).
        if min_weight:
            try:
                w = int(min_weight)
                qs = qs.filter(
                    Q(cargo_weight_kg__gte=int(w * 0.8)) | Q(cargo_weight_kg__isnull=True)
                )
            except ValueError:
                pass

        if max_weight:
            try:
                w = int(max_weight)
                qs = qs.filter(
                    Q(cargo_weight_kg__lte=int(w * 1.2)) | Q(cargo_weight_kg__isnull=True)
                )
            except ValueError:
                pass

        if qs.count() == 0 and (origin or destination or cargo_type):
            search_text = f"{origin} {destination} {cargo_type}".strip()
            qs = fuzzy_search(search_text)
        else:
            qs = qs.order_by("-posted_at")

        return qs


class CargoDetailView(generics.RetrieveAPIView):
    queryset = CargoListing.objects.filter(is_active=True)
    serializer_class = CargoListingSerializer
    permission_classes = [IsAuthenticated]


class CargoCreateView(generics.CreateAPIView):
    """Scraper va bot uchun ichki endpoint — yuk e'lonini saqlash."""
    queryset = CargoListing.objects.all()
    serializer_class = CargoListingCreateSerializer
    permission_classes = [AllowAny]  # Ichki tarmoqda ishlatiladi, production'da IP whitelist qo'shing

    def create(self, request, *args, **kwargs):
        # 1) Bir guruhdagi bir xabar ikki marta yozilmasin
        source_group = request.data.get("source_group")
        message_id = request.data.get("telegram_message_id")
        if source_group and message_id:
            existing = CargoListing.objects.filter(
                source_group_id=source_group,
                telegram_message_id=message_id,
            ).first()
            if existing:
                return Response(
                    CargoListingCreateSerializer(existing).data,
                    status=status.HTTP_200_OK,
                )

        window_start = timezone.now() - timedelta(hours=DEDUP_WINDOW_HOURS)

        # 2) Matn-hash bo'yicha takror: aynan bir xil matn
        raw_text = request.data.get("raw_text", "")
        chash = content_hash(raw_text)
        if chash:
            existing = CargoListing.objects.filter(
                content_hash=chash, created_at__gte=window_start,
            ).first()
            if existing:
                return Response(CargoListingCreateSerializer(existing).data, status=status.HTTP_200_OK)

        # 3) Semantik takror: bir telefon + bir yo'nalish (matn biroz o'zgarsa ham ushlaydi)
        lkey = listing_key(
            request.data.get("contact_info", ""),
            request.data.get("origin_region", ""),
            request.data.get("destination_region", ""),
        )
        if lkey:
            existing = CargoListing.objects.filter(
                listing_key=lkey, created_at__gte=window_start,
            ).first()
            if existing:
                return Response(CargoListingCreateSerializer(existing).data, status=status.HTTP_200_OK)

        # Hash va kalitlarni saqlash uchun qo'shamiz
        request.data["content_hash"] = chash
        request.data["listing_key"] = lkey
        # Mashina turini standartlashtiramiz (filter dublikatlarini oldini olish)
        if request.data.get("vehicle_type"):
            request.data["vehicle_type"] = normalize_vehicle(request.data["vehicle_type"])
        return super().create(request, *args, **kwargs)


class CargoCloseView(APIView):
    """
    E'lonni arxivlaydi (is_active=False). Scraper guruhda e'longa
    "yopildi/tushdi/ketdi" reply kelganda chaqiradi.
    """
    permission_classes = [AllowAny]  # ichki

    def post(self, request):
        source_group = request.data.get("source_group")
        message_id = request.data.get("telegram_message_id")
        if not (source_group and message_id):
            return Response({"error": "source_group va telegram_message_id kerak"},
                            status=status.HTTP_400_BAD_REQUEST)
        updated = CargoListing.objects.filter(
            source_group_id=source_group,
            telegram_message_id=message_id,
            is_active=True,
        ).update(is_active=False)
        return Response({"closed": updated})


class RegionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """
        role=origin  -> mavjud yuklardagi barcha jo'natish regionlari
        role=destination&origin=X -> X dan ketadigan mavjud yuklardagi manzillar
        Faqat haqiqatan yuk bor joylar qaytariladi (natija topilmadi bo'lmasligi uchun).
        """
        role = request.query_params.get("role", "origin")
        origin = request.query_params.get("origin", "").strip()

        qs = CargoListing.objects.filter(is_active=True)

        if role == "destination":
            if origin:
                qs = qs.filter(origin_region__iexact=origin)
            field = "destination_region"
        else:
            field = "origin_region"

        # Eng ko'p yuk bor regionlar birinchi (yirik shaharlar tepada)
        regions = (
            qs.exclude(**{field: ""})
            .exclude(**{f"{field}__isnull": True})
            .values(field)
            .annotate(c=Count("id"))
            .order_by("-c")
        )
        return Response(clean_distinct(regions, field))


class CargoTypesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """Tanlangan yo'nalishda (origin/destination) mavjud yuk turlari."""
        origin = request.query_params.get("origin", "").strip()
        destination = request.query_params.get("destination", "").strip()

        qs = CargoListing.objects.filter(is_active=True)
        if origin:
            qs = qs.filter(origin_region__iexact=origin)
        if destination:
            qs = qs.filter(destination_region__iexact=destination)

        types = (
            qs.exclude(cargo_type="")
            .values("cargo_type")
            .annotate(c=Count("id"))
            .order_by("-c")
        )
        return Response(clean_distinct(types, "cargo_type"))


class VehicleTypesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """Tanlangan yo'nalish va yuk turida mavjud mashina turlari."""
        origin = request.query_params.get("origin", "").strip()
        destination = request.query_params.get("destination", "").strip()
        cargo_type = request.query_params.get("cargo_type", "").strip()

        qs = CargoListing.objects.filter(is_active=True)
        if origin:
            qs = qs.filter(origin_region__iexact=origin)
        if destination:
            qs = qs.filter(destination_region__iexact=destination)
        if cargo_type:
            qs = qs.filter(cargo_type__iexact=cargo_type)

        types = (
            qs.exclude(vehicle_type="")
            .exclude(vehicle_type__isnull=True)
            .values("vehicle_type")
            .annotate(c=Count("id"))
            .order_by("-c")
        )
        return Response(clean_distinct(types, "vehicle_type"))
