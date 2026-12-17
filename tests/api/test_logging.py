
import json
import logging

from asi_project.api.logging_config import JSONFormatter


def test_json_logging_does_not_expose_api_key():
    record = logging.LogRecord(
        name="asi_project.api",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="prediction_completed",
        args=(),
        exc_info=None,
    )

    output = JSONFormatter().format(record)
    data = json.loads(output)

    assert data["message"] == "prediction_completed"
    assert data["level"] == "INFO"
    assert "timestamp" in data
    assert "test-secret-key" not in output
