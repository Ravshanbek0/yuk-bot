"""
Scraper va bot uchun ichki (internal) API endpointlari.
Production'da bu URL'lar faqat ichki tarmoqdan ko'rinishi kerak (nginx IP whitelist).
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .models import SourceGroup
from .serializers import SourceGroupSerializer


class InternalSourceGroupsView(APIView):
    """Scraper faol guruhlar ro'yxatini oladi."""
    permission_classes = [AllowAny]

    def get(self, request):
        groups = SourceGroup.objects.filter(is_active=True).values(
            "id", "telegram_chat_id", "title", "username"
        )
        return Response(list(groups))
