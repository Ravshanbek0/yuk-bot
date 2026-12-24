from django.test import Client


def test_openapi_schema_documents_the_health_endpoint() -> None:
    response = Client().get("/api/v1/schema", {"format": "json"})

    assert response.status_code == 200
    operation = response.json()["paths"]["/api/v1/health"]["get"]
    assert operation["operationId"] == "health"
    # The 503 body is documented too: the frontend types the degraded state.
    assert {"200", "503"} <= set(operation["responses"])
