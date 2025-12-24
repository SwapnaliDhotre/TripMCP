# Trip Planning MCP Server Setup

## Requirements

Create a `requirements.txt` file:

```txt
mcp>=0.3.0
httpx>=0.25.0
python-dotenv>=1.0.0
google-adk
beautifulsoup4
requests
```

## Environment Variables

Create a `.env` file with your API keys:

```env
# Uber API (from your developer account)
UBER_CLIENT_ID=your_uber_client_id
UBER_CLIENT_SECRET=your_uber_client_secret

# Google Maps API
GOOGLE_MAPS_API_KEY=your_google_maps_api_key

# OpenWeather API (free tier)
OPENWEATHER_API_KEY=your_openweather_api_key

# News API (free tier)
NEWS_API_KEY=your_news_api_key

# Spotify API (free tier)
SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
```

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
uv add mcp[cli] httpx

# Make the server executable
chmod +x trip_mcp_server.py
```

## API Key Setup Instructions

### 1. Google Maps API
- Go to [Google Cloud Console](https://console.cloud.google.com/)
- Enable Maps JavaScript API, Places API, Directions API, Geocoding API
- Create an API key

### 2. OpenWeather API
- Sign up at [OpenWeatherMap](https://openweathermap.org/api)
- Get your free API key

### 3. News API
- Sign up at [NewsAPI](https://newsapi.org/)
- Get your free API key

### 4. Spotify API
- Go to [Spotify for Developers](https://developer.spotify.com/)
- Create an app and get Client ID and Secret

### 5. Uber API
- You mentioned you already have access to Uber Developer
- Use your existing credentials

## Running the Server

```bash
python trip_mcp_server.py
```

## Testing with Claude Desktop

Add this to your Claude Desktop config:

```json
{
  "mcpServers": {
    "trip-planner": {
      "command": "python",
      "args": ["/path/to/your/trip_mcp_server.py"],
      "env": {
        "UBER_CLIENT_ID": "your_uber_client_id",
        "UBER_CLIENT_SECRET": "your_uber_client_secret",
        "GOOGLE_MAPS_API_KEY": "your_google_maps_api_key",
        "OPENWEATHER_API_KEY": "your_openweather_api_key",
        "NEWS_API_KEY": "your_news_api_key",
        "SPOTIFY_CLIENT_ID": "your_spotify_client_id",
        "SPOTIFY_CLIENT_SECRET": "your_spotify_client_secret"
      }
    }
  }
}
```
If you want to use uv command instead of python to run the mcp server(recommended) use this json: 

```json
{
  "mcpServers": {
    "trip-planner": {
      "command": "uv",
      "args": [
        "--directory",
        "C:\\ABSOLUTE\\PATH\\TO\\PARENT\\FOLDER\\weather"
        "run",
        "weather.py"
      ],
      "env": {
        "UBER_CLIENT_ID": "your_uber_client_id",
        "UBER_CLIENT_SECRET": "your_uber_client_secret",
        "GOOGLE_MAPS_API_KEY": "your_google_maps_api_key",
        "OPENWEATHER_API_KEY": "your_openweather_api_key",
        "NEWS_API_KEY": "your_news_api_key",
        "SPOTIFY_CLIENT_ID": "your_spotify_client_id",
        "SPOTIFY_CLIENT_SECRET": "your_spotify_client_secret"
      }
    }
  }
}
```

## Available Tools

1. **plan_trip** - Plan routes with Google Maps
2. **get_uber_estimate** - Get ride estimates 
3. **get_weather_forecast** - Weather for destinations
4. **search_places_nearby** - Find restaurants, attractions, etc.
5. **get_local_news** - Local news for destinations
6. **create_trip_playlist** - Spotify playlist creation
7. **find_local_music** - Discover regional music
8. **get_travel_podcasts** - Travel podcast recommendations

## Example Usage

Once connected to Claude Desktop, you can ask:

- "Plan a trip from New York to Boston with a stop in Hartford"
- "What's the weather like in Paris for the next 3 days?"
- "Find good restaurants near Times Square"
- "Create a chill playlist for my 2-hour drive"
- "Get me an Uber estimate from JFK to Manhattan"
- "What's the latest news in Tokyo?"

## Notes

- Some APIs (Spotify, Uber) have complex OAuth flows - this demo includes simplified/mock implementations
- The Uber API integration is basic - full implementation requires proper OAuth
- Spotify tools return mock data - real implementation needs user authentication
- All other APIs (Google Maps, Weather, News) are fully functional

## Next Steps

1. Get your API keys from the services above
2. Test individual tools to make sure APIs work
3. Enhance the Spotify and Uber integrations with proper OAuth
4. Add error handling and rate limiting
5. Scale to microservices when needed