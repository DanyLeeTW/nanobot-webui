import type { Tool } from '../types';

// Returns '' in dev (proxy handles /api/*), or the explicit base URL in production
const getApiBaseUrl = () => import.meta.env.VITE_API_BASE_URL || '';

// Default built-in tools (fallback if API is unavailable)
export const defaultTools: Tool[] = [
  { name: 'web_search', icon: '🔍', description: 'Search the web with multi-engine routing', usageCount: 0, status: 'idle' },
  { name: 'read_file', icon: '📄', description: 'Read contents of a file', usageCount: 0, status: 'idle' },
  { name: 'write_file', icon: '✏️', description: 'Write content to a file', usageCount: 0, status: 'idle' },
  { name: 'exec', icon: '⚡', description: 'Execute a shell command', usageCount: 0, status: 'idle' },
  { name: 'search_memory', icon: '🧠', description: 'Semantic search over vector memory', usageCount: 0, status: 'idle' },
  { name: 'schedule', icon: '📅', description: 'Create a scheduled task (cron or one-shot)', usageCount: 0, status: 'idle' },
  { name: 'create_tool', icon: '🔧', description: 'Create a new runtime Python tool', usageCount: 0, status: 'idle' },
  { name: 'self_check', icon: '🩺', description: 'Run system diagnostics and health check', usageCount: 0, status: 'idle' },
  { name: 'send_message', icon: '💬', description: 'Send a notification message', usageCount: 0, status: 'idle' },
];

/**
 * Fetch available tools from the backend API
 * Falls back to default tools if API is unavailable
 */
export async function fetchMcpServers(): Promise<Tool[]> {
  const baseUrl = getApiBaseUrl();

  try {
    const response = await fetch(`${baseUrl}/api/tools`, {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
      },
    });

    if (!response.ok) {
      console.warn(`Failed to fetch tools: ${response.status} ${response.statusText}`);
      return defaultTools;
    }

    const data = await response.json();

    if (data.tools && Array.isArray(data.tools)) {
      console.log(`[Tools] Loaded ${data.tools.length} tools from backend`);
      return data.tools;
    }

    return defaultTools;
  } catch (error) {
    console.warn('[Tools] Failed to fetch tools from API, using defaults:', error);
    return defaultTools;
  }
}
