from django.test import TestCase
from django.utils import timezone
from unittest.mock import patch
from cargo.models import CargoListing, SourceGroup
from cargo.constants import normalize_region


class NormalizeRegionTests(TestCase):
    def test_alias_normalization(self):
        self.assertEqual(normalize_region("toshkent shahri"), "Toshkent")
        self.assertEqual(normalize_region("russia"), "Rossiya")
        self.assertEqual(normalize_region("kazakhstan"), "Qozog'iston")

    def test_unknown_region_returned_as_is(self):
        self.assertEqual(normalize_region("Yangi shahar"), "Yangi shahar")

    def test_empty_string(self):
        self.assertEqual(normalize_region(""), "")


class CargoListingModelTests(TestCase):
    def setUp(self):
        self.group = SourceGroup.objects.create(
            telegram_chat_id=-1001234567890,
            title="Test guruh",
        )

    def test_create_cargo_listing(self):
        listing = CargoListing.objects.create(
            source_group=self.group,
            telegram_message_id=1,
            raw_text="Toshkentdan Samarqandga 10 tonna sement, tent kerak",
            origin_region="Toshkent",
            destination_region="Samarqand",
            cargo_type="sement",
            cargo_weight_kg=10000,
            vehicle_type="tent",
            price="kelishiladi",
            contact_info="+998901234567",
            posted_at=timezone.now(),
            ai_parsed=True,
            ai_confidence=0.95,
        )
        self.assertEqual(str(listing), "Toshkent → Samarqand | sement")
        self.assertTrue(listing.is_active)

    def test_default_ordering(self):
        now = timezone.now()
        CargoListing.objects.create(
            telegram_message_id=1, raw_text="old", posted_at=now,
            origin_region="A", destination_region="B", cargo_type="x",
        )
        CargoListing.objects.create(
            telegram_message_id=2, raw_text="new", posted_at=now,
            origin_region="C", destination_region="D", cargo_type="y",
        )
        listings = list(CargoListing.objects.all())
        self.assertEqual(listings[0].telegram_message_id, 2)
