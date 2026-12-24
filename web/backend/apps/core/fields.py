"""Serializer fields shared by the API."""

from datetime import UTC, tzinfo

from rest_framework import serializers


class UTCDateTimeField(serializers.DateTimeField):
    """A moment written in UTC (`2026-12-24T09:30:00Z`), whatever the server's time zone.

    Times are stored and sent in UTC; showing them in Asia/Tashkent is the client's job.
    A fixed offset in the API means the same value reads the same everywhere.
    """

    def default_timezone(self) -> tzinfo:
        return UTC
