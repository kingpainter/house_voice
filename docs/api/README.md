# House Voice – API

**Version:** 3.15.0 | **Last Updated:** 2026-11-28

Three ways to use House Voice from other code:

| Interface | Use it for | Doc |
|-----------|-----------|-----|
| Services | Speaking, managing events from automations or external programs | [services.md](services.md) |
| Bus events | Reacting to speech started, finished, failed or skipped | [events.md](events.md) |
| WebSocket API | The sidebar panel and its data (internal, but stable) | [../websocket_api.md](../websocket_api.md) |

Services and bus events are the public integration points. The WebSocket API serves the panel and may change between minor versions; check the changelog before relying on it.
