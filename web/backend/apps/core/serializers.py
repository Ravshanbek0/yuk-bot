from rest_framework import serializers

# Named once so the OpenAPI schema (and the generated TypeScript) has one type for each.
COMPONENT_STATES = ["ok", "down"]
HEALTH_STATUSES = ["ok", "degraded"]


class HealthSerializer(serializers.Serializer[dict[str, str]]):
    status = serializers.ChoiceField(choices=HEALTH_STATUSES)
    database = serializers.ChoiceField(choices=COMPONENT_STATES)
    redis = serializers.ChoiceField(choices=COMPONENT_STATES)
    data_source = serializers.CharField(help_text="Active data source. Only 'demo' exists today.")
