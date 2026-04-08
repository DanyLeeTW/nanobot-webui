#!/usr/bin/env python3
"""Test script to verify SSE streaming endpoint works."""

import asyncio
import json
from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, unittest_run_loop

from nanobot.api.server import create_app


class MockAgentLoop:
    """Mock AgentLoop for testing."""

    async def process_direct(self, content, session_key, channel, chat_id):
        """Simulate agent processing."""
        # Simulate some processing time
        await asyncio.sleep(0.1)

        class MockResponse:
            def __init__(self):
                self.content = f"Mock response to: {content}"

        return MockResponse()


class TestSSEEndpoint(AioHTTPTestCase):
    """Test SSE endpoint with mock agent."""

    async def get_application(self):
        """Create test app with mock agent."""
        self.agent_loop = MockAgentLoop()
        return create_app(self.agent_loop)

    @unittest_run_loop
    async def test_health_check(self):
        """Test health endpoint."""
        resp = await self.client.get('/health')
        assert resp.status == 200
        data = await resp.json()
        print(f"✓ Health check: {data}")

    @unittest_run_loop
    async def test_sse_streaming(self):
        """Test SSE streaming endpoint."""
        print("\n=== Testing SSE Streaming ===")

        async with self.client.post(
            '/api/chat/stream',
            json={'message': 'Hello, agent!'}
        ) as resp:
            print(f"Status: {resp.status}")
            print(f"Content-Type: {resp.content_type}")
            assert resp.status == 200
            assert 'text/event-stream' in resp.content_type

            # Read events
            events = []
            event_type = None
            async for line in resp.content:
                line_text = line.decode('utf-8').strip()
                if line_text.startswith('event:'):
                    event_type = line_text[7:].strip()
                    print(f"  Event: {event_type}")
                elif line_text.startswith('data:'):
                    data = json.loads(line_text[5:].strip())
                    if event_type:
                        events.append({'type': event_type, 'data': data})
                        print(f"  Data: {data}")

            # Verify events
            event_types = [e['type'] for e in events]
            assert 'thinking' in event_types, "Missing 'thinking' event"
            assert 'response' in event_types, "Missing 'response' event"
            assert 'done' in event_types, "Missing 'done' event"

            print(f"\n✓ Received {len(events)} events")
            print(f"✓ Event types: {event_types}")

            # Check response content
            response_event = next(e for e in events if e['type'] == 'response')
            assert 'Hello, agent!' in response_event['data']['content']
            print(f"✓ Response content correct: {response_event['data']['content']}")

    @unittest_run_loop
    async def test_error_handling(self):
        """Test error handling for missing message."""
        print("\n=== Testing Error Handling ===")

        resp = await self.client.post(
            '/api/chat/stream',
            json={}
        )
        assert resp.status == 400
        data = await resp.json()
        print(f"✓ Error response: {data}")
        assert 'error' in data
        assert 'message field is required' in data['error']['message']


if __name__ == '__main__':
    import unittest
    print("=" * 60)
    print("Frontend Integration Test Suite")
    print("=" * 60)
    unittest.main(verbosity=2)
