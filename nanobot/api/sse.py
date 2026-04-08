"""Server-Sent Events (SSE) support for real-time streaming.

Provides helpers for creating SSE responses compatible with the EventSource API.
"""

from __future__ import annotations

import json
from typing import Any, AsyncGenerator

from aiohttp import web


async def sse_response(
    generator: AsyncGenerator[dict[str, Any], None]
) -> web.Response:
    """Create an SSE response from an async generator.

    Args:
        generator: Async generator yielding event dicts with 'type' and 'data' keys

    Returns:
        web.Response with text/event-stream content type

    Event format:
        event: <type>
        data: <json data>

        <blank line>
    """
    async def stream():
        async for event in generator:
            yield f"event: {event['type']}\n".encode('utf-8')
            yield f"data: {json.dumps(event['data'])}\n\n".encode('utf-8')

    return web.Response(
        body=stream(),
        content_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',  # Disable nginx buffering
        }
    )


def create_event(event_type: str, data: dict[str, Any]) -> dict[str, Any]:
    """Create an SSE event dict.

    Args:
        event_type: Event type string (e.g., 'thinking', 'tool_start', 'response')
        data: Event data dictionary (will be JSON-encoded)

    Returns:
        Event dict with 'type' and 'data' keys

    Example:
        >>> create_event('thinking', {'content': 'Processing...'})
        {'type': 'thinking', 'data': {'content': 'Processing...'}}
    """
    return {'type': event_type, 'data': data}