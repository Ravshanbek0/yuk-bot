"""Query-string validation shared by every endpoint."""

from typing import Any

from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.serializers import Serializer


def parse_query(serializer_class: type[Serializer[Any]], request: Request) -> dict[str, Any]:
    """Validated query parameters, or a 400 in the standard error format.

    Unknown parameters are refused rather than ignored: a typo such as `weight_mn=5`
    would otherwise return unfiltered results that look like a correct answer.
    """
    known = set(serializer_class().fields)
    unknown = sorted(set(request.query_params) - known)
    if unknown:
        raise ValidationError({name: ["Unknown parameter."] for name in unknown})
    serializer = serializer_class(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)
