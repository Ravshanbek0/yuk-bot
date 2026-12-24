import logging

from apps.core.log_filters import NoQueryString


def access_record(path: str) -> logging.LogRecord:
    # the exact shape uvicorn logs: client, method, path with query, http version, status
    return logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("172.18.0.1:5000", "GET", path, "1.1", 200),
        None,
    )


def test_the_query_string_is_cut_off_but_the_rest_of_the_access_line_stays() -> None:
    record = access_record("/api/v1/locations?q=%2B998901234567&limit=5")

    assert NoQueryString().filter(record) is True

    assert record.getMessage() == '172.18.0.1:5000 - "GET /api/v1/locations HTTP/1.1" 200'
    assert "998901234567" not in record.getMessage()


def test_a_line_without_a_query_string_is_unchanged() -> None:
    record = access_record("/api/v1/loads/map")

    NoQueryString().filter(record)

    assert record.getMessage() == '172.18.0.1:5000 - "GET /api/v1/loads/map HTTP/1.1" 200'


def test_records_of_any_other_shape_pass_through_untouched() -> None:
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "a ? b %s", ("c?d",), None)

    assert NoQueryString().filter(record) is True
    assert record.getMessage() == "a ? b c?d"


def test_the_filter_is_wired_to_uvicorns_access_logger_and_client_errors_are_not_logged() -> None:
    access = logging.getLogger("uvicorn.access")
    request_log = logging.getLogger("django.request")

    assert any(isinstance(f, NoQueryString) for f in access.filters)
    # a 400/404 line would carry the path the visitor asked for
    assert not request_log.isEnabledFor(logging.WARNING)
    assert request_log.isEnabledFor(logging.ERROR)  # server faults are still logged
