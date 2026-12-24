"""Log filters that keep what a visitor typed out of the logs."""

import logging


class NoQueryString(logging.Filter):
    """Cut the query string off uvicorn's access lines.

    The line is `client - "GET /path?query HTTP/1.1" 200`. The query string is where a search
    box text or a filter value ends up, and a visitor can type anything there, a phone number
    included. The method, the path and the status are what an access log is needed for.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        # uvicorn logs (client, method, path_with_query, http_version, status)
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            record.args = (*args[:2], args[2].split("?", 1)[0], *args[3:])
        return True
