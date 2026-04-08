"""Tests for SSE streaming endpoint."""

from __future__ import annotations

import json

from aiohttp.test_utils import AioHTTPTestCase

from nanobot.api.server import create_app


class MockAgentLoop:
    """Mock AgentLoop for testing."""

    async def process_direct(self, content, session_key, channel, chat_id):
        """Mock process_direct that returns a simple response."""
        _ = session_key, channel, chat_id  # Unused parameters

        class MockResponse:
            def __init__(self):
                self.content = f"Processed: {content}"

        return MockResponse()


class TestSSEStreaming(AioHTTPTestCase):
    """Test SSE streaming endpoint."""

    async def get_application(self):
        """Create test application."""
        agent_loop = MockAgentLoop()
        return create_app(agent_loop)

    async def test_sse_stream_basic(self):
        """Test basic SSE streaming functionality."""
        async with self.client.request(
            'POST',
            '/api/chat/stream',
            json={'message': 'Test message'},
        ) as resp:
            assert resp.status == 200
            assert resp.content_type == 'text/event-stream'

            # Read the stream
            events = []
            event_type = None
            async for line in resp.content:
                line_text = line.decode('utf-8').strip()
                if line_text.startswith('event:'):
                    event_type = line_text[7:].strip()
                elif line_text.startswith('data:'):
                    data = json.loads(line_text[5:].strip())
                    if event_type:
                        events.append({'type': event_type, 'data': data})

            # Should have thinking, response, and done events
            event_types = [e['type'] for e in events]
            assert 'thinking' in event_types
            assert 'response' in event_types
            assert 'done' in event_types

            # Check response content
            response_event = next(e for e in events if e['type'] == 'response')
            assert 'Processed: Test message' in response_event['data']['content']

    async def test_sse_stream_missing_message(self):
        """Test error handling when message is missing."""
        async with self.client.request(
            'POST',
            '/api/chat/stream',
            json={},
        ) as resp:
            assert resp.status == 400
            data = await resp.json()
            assert 'error' in data
            assert 'message field is required' in data['error']['message']

    async def test_sse_stream_invalid_json(self):
        """Test error handling for invalid JSON."""
        async with self.client.request(
            'POST',
            '/api/chat/stream',
            data='not json',
        ) as resp:
            assert resp.status == 400
            data = await resp.json()
            assert 'error' in data
