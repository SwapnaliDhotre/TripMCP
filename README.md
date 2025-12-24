new-trip — Trip Planning MCP Server

**Project Overview**
- **Name:** Trip Planner
- **Description:** An MCP (Model Context Protocol) server and example clients for trip planning. Integrates Google Maps, weather, news, Uber estimates and Spotify playlist tools so AI agents can call high-level tools (plan routes, get weather, search places, create playlists, etc.).

**Features**
- **Plan trips:** Google Maps Directions integration (`plan_trip`).
- **Ride estimates:** Simple Uber estimate tool (`get_uber_estimate`).
- **Weather:** Forecasts via Weather API (`get_weather_forecast`).
- **Local search:** Find places using Google Places (`search_places_nearby`).
- **News & media:** Local news, music discovery, playlist and podcast helpers.

**Requirements**
- **Python:** >= 3.13 (required for latest MCP tooling).
- **Dependencies:** See [requirements.txt](requirements.txt).

**Environment**
Copy `.env` and set the API keys used by the server:

UBER_CLIENT_ID
UBER_CLIENT_SECRET
GOOGLE_MAPS_API_KEY
WEATHER_API_KEY (OpenWeather)
NEWS_API_KEY
SPOTIFY_CLIENT_ID
SPOTIFY_CLIENT_SECRET
OPENAI_API_KEY
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY

**Installation**
```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install "mcp[cli]>=1.9.1" httpx
```

## 🚀 Quick Start

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python server.py
```
Then, in another terminal:
```
python trip-mcp-sse-client.py
```

**Files of interest**
- `server.py`: MCP server and tool implementations.
- `trip-mcp-sse-client.py`, `trip-mcp-stdio-client.py`: example clients showing SSE and stdio usage.
- `openai-sse-client.py`, `openai-stdio-client.py`: OpenAI-based example clients that demonstrate tool calls.
- `pyproject.toml`, `requirements.txt`: project metadata and dependencies.
---
