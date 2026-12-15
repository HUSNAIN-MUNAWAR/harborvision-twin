from __future__ import annotations

import base64
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import browser_bridge  # noqa: E402


class FakeSseResponse:
    status_code = 200
    headers = {"content-type": "text/event-stream", "cache-control": "no-cache"}

    def __init__(self) -> None:
        self.closed = False

    def iter_content(self, chunk_size: int):
        assert chunk_size == 4096
        yield b"event: heartbeat\n"
        yield b'data: {"time":"2026-12-15T00:00:00+00:00"}\n\n'
        raise AssertionError("the bridge should stop after the first complete SSE frame")

    def close(self) -> None:
        self.closed = True


def test_sse_bridge_reads_one_real_frame_and_closes_stream():
    response = FakeSseResponse()
    calls: list[dict] = []

    def fake_request(method, target, **kwargs):
        calls.append({"method": method, "target": target, **kwargs})
        return response

    with patch.object(browser_bridge.requests, "request", fake_request):
        result = browser_bridge.api_bridge(
            "/api/v1/events/stream",
            "GET",
            {"Authorization": "Bearer access-token"},
            None,
        )

    assert result["status"] == 200
    assert result["headers"]["content-type"] == "text/event-stream"
    assert "cache-control" in result["headers"]
    assert "content-length" not in result["headers"]
    assert "connection" not in result["headers"]
    assert "event: heartbeat" in base64.b64decode(result["body_b64"]).decode()
    assert response.closed is True
    assert calls[0]["stream"] is True
    assert calls[0]["timeout"] == (10, 2)


def test_sse_bridge_stops_at_bounded_chunk_and_closes_stream():
    class LargeSseResponse(FakeSseResponse):
        headers = {"content-type": "text/event-stream", "content-length": "999999"}

        def iter_content(self, chunk_size: int):
            assert chunk_size == 4096
            yield b"x" * (browser_bridge.SSE_MAX_BYTES + 17)
            raise AssertionError("the bridge should stop at the byte bound")

    response = LargeSseResponse()

    with patch.object(browser_bridge.requests, "request", return_value=response):
        result = browser_bridge.api_bridge("/api/v1/events/stream", "GET", {}, None)

    assert len(base64.b64decode(result["body_b64"])) == browser_bridge.SSE_MAX_BYTES
    assert result["headers"] == {"content-type": "text/event-stream"}
    assert response.closed is True


if __name__ == "__main__":
    test_sse_bridge_reads_one_real_frame_and_closes_stream()
    test_sse_bridge_stops_at_bounded_chunk_and_closes_stream()
    print("browser_bridge SSE checks passed")
