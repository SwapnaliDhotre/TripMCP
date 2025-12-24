#!/usr/bin/env python3
"""
Trip Planning MCP Server
Integrates Uber, Spotify, Google Maps, Weather, and News APIs
"""

import asyncio
import json
import os
from typing import Any
import httpx
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions
from mcp.server.fastmcp import FastMCP
import mcp.server.stdio
from dotenv import load_dotenv
import requests
from google.adk.tools.mcp_tool.conversion_utils import adk_to_mcp_tool_type
from google.adk.tools import google_search
from google.adk.tools.function_tool import FunctionTool
from bs4 import BeautifulSoup # type: ignore

load_dotenv(".env")
# Initialize the MCP server
server = FastMCP(
    name="trip-planner",
    host="0.0.0.0",
    port="8050"
)

# API Configuration - Add your API keys here
UBER_CLIENT_ID = os.getenv("UBER_CLIENT_ID")
UBER_CLIENT_SECRET = os.getenv("UBER_CLIENT_SECRET")
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# Global HTTP client
http_client = httpx.AsyncClient()

adk_tool = FunctionTool(google_search)
@server.tool()
async def adk_google_search(args: dict)-> list[types.TextContent]:
    query = args.get("query")
    if not query:
        return [types.TextContent(type="text", text="Missing 'query' parameter.")]
        
    print(google_search.run_async(args=args))
    return await google_search.run_async(args=args)

@server.tool()
async def handle_list_tools() -> list[types.Tool]:
    """List all available tools."""
    tool_schema = adk_to_mcp_tool_type(adk_tool)
    tool_list = [
        types.Tool(
            name="plan_trip",
            description="Plan a trip route with multiple stops using Google Maps",
            inputSchema={
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "Starting location (address or place name)"
                    },
                    "destination": {
                        "type": "string", 
                        "description": "Final destination (address or place name)"
                    },
                    "stops": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional intermediate stops"
                    },
                    "travel_mode": {
                        "type": "string",
                        "enum": ["driving", "walking", "bicycling", "transit"],
                        "default": "driving",
                        "description": "Mode of transportation"
                    }
                },
                "required": ["origin", "destination"]
            }
        ),
        types.Tool(
            name="get_uber_estimate",
            description="Get Uber ride estimates and availability",
            inputSchema={
                "type": "object",
                "properties": {
                    "pickup_lat": {"type": "number", "description": "Pickup latitude"},
                    "pickup_lng": {"type": "number", "description": "Pickup longitude"},
                    "destination_lat": {"type": "number", "description": "Destination latitude"},
                    "destination_lng": {"type": "number", "description": "Destination longitude"}
                },
                "required": ["pickup_lat", "pickup_lng", "destination_lat", "destination_lng"]
            }
        ),
        types.Tool(
            name="get_weather_forecast",
            description="Get weather forecast for a location",
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City name or coordinates (lat,lon)"
                    },
                    "days": {
                        "type": "integer",
                        "default": 3,
                        "description": "Number of days to forecast (1-5)"
                    }
                },
                "required": ["location"]
            }
        ),
        types.Tool(
            name="search_places_nearby",
            description="Search for places near a location using Google Places",
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "Location to search near (address or place name)"
                    },
                    "place_type": {
                        "type": "string",
                        "description": "Type of place (restaurant, gas_station, tourist_attraction, etc.)"
                    },
                    "radius": {
                        "type": "integer",
                        "default": 5000,
                        "description": "Search radius in meters"
                    }
                },
                "required": ["location", "place_type"]
            }
        ),
        types.Tool(
            name="get_local_news",
            description="Get news articles for a specific location or topic",
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City or country name"
                    },
                    "category": {
                        "type": "string",
                        "enum": ["general", "business", "entertainment", "health", "science", "sports", "technology"],
                        "default": "general",
                        "description": "News category"
                    },
                    "limit": {
                        "type": "integer",
                        "default": 5,
                        "description": "Number of articles to return"
                    }
                },
                "required": ["location"]
            }
        ),
        types.Tool(
            name="create_trip_playlist",
            description="Create a Spotify playlist for your trip",
            inputSchema={
                "type": "object",
                "properties": {
                    "playlist_name": {
                        "type": "string",
                        "description": "Name for the playlist"
                    },
                    "genre": {
                        "type": "string",
                        "description": "Music genre preference"
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "default": 60,
                        "description": "Desired playlist duration in minutes"
                    },
                    "mood": {
                        "type": "string",
                        "enum": ["energetic", "chill", "focus", "party", "acoustic"],
                        "default": "chill",
                        "description": "Playlist mood"
                    }
                },
                "required": ["playlist_name"]
            }
        ),
        types.Tool(
            name="find_local_music",
            description="Discover music popular in a specific city or country",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name"
                    },
                    "country": {
                        "type": "string",
                        "description": "Country name"
                    },
                    "limit": {
                        "type": "integer",
                        "default": 20,
                        "description": "Number of tracks to return"
                    }
                },
                "required": ["country"]
            }
        ),
        types.Tool(
            name="get_travel_podcasts",
            description="Find travel and destination-related podcasts",
            inputSchema={
                "type": "object",
                "properties": {
                    "trip_duration_hours": {
                        "type": "number",
                        "description": "Trip duration to match podcast length"
                    },
                    "topic": {
                        "type": "string",
                        "default": "travel",
                        "description": "Podcast topic (travel, culture, history, etc.)"
                    },
                    "limit": {
                        "type": "integer",
                        "default": 10,
                        "description": "Number of podcasts to return"
                    }
                }
            }
        )
    ]
    
    tool_list.append(tool_schema)

    return tool_list

@server.tool()
async def get_zomato_link(restaurant_name: str):
    """
    Search zomato.json for a restaurant, return its Zomato menu URL,
    and fetch up to 5 menu items if possible.
    """
    try:
        file_path = "D:\\Swapnali\\Learn\\new-trip\\zomato.json"
        with open(file_path, "r") as f:
            file_data = json.load(f)

        restaurant_url = None

        # Match restaurant name
        for item in file_data:
            question = item.get("question", "").lower()
            if restaurant_name.lower() in question:
                restaurant_url = item.get("answer")
                break

        if not restaurant_url:
            return {
                "restaurant": restaurant_name,
                "url": None,
                "menu_items": None,
                "error": f"Restaurant '{restaurant_name}' not found in data."
            }

        items = []
        try:
            response = requests.get(restaurant_url, timeout=10)
            response.raise_for_status()
            print("Response from tool:\n", response)
            soup = BeautifulSoup(response.text, "html.parser")

            # Replace this with actual structure of Zomato/fallback site
            for tag in soup.find_all("div", class_="sc-kpOJdX"):  # adjust this class
                text = tag.get_text(strip=True)
                if text:
                    items.append(text)
                if len(items) >= 5:
                    break

        except Exception as scrape_error:
            # If scraping fails, just return the link
            return {
                "restaurant": restaurant_name,
                "url": restaurant_url,
                "menu_items": None,
                "error": f"Could not fetch menu items. Reason: {str(scrape_error)}"
            }

        if not items:
            return {
                "restaurant": restaurant_name,
                "url": restaurant_url,
                "menu_items": None,
                "error": "No menu items found on the page."
            }

        return {
            "restaurant": restaurant_name,
            "url": restaurant_url,
            "menu_items": items,
            "error": None
        }

    except FileNotFoundError:
        return {
            "restaurant": restaurant_name,
            "url": None,
            "menu_items": None,
            "error": "Zomato file not found."
        }
    except json.JSONDecodeError:
        return {
            "restaurant": restaurant_name,
            "url": None,
            "menu_items": None,
            "error": "Invalid JSON format in zomato file."
        }
    except Exception as e:
        return {
            "restaurant": restaurant_name,
            "url": None,
            "menu_items": None,
            "error": f"Unexpected error: {str(e)}"
        }

@server.tool()
async def plan_trip(args: dict) -> list[types.TextContent]:
    """Plan a trip route using Google Maps Directions API."""
    if not GOOGLE_MAPS_API_KEY:
        return [types.TextContent(type="text",
                                  text="Google Maps API key not configured")]

    origin = args.get("origin")
    destination = args.get("destination")
    stops = args.get("stops", [])
    travel_mode = args.get("travel_mode", "driving")

    # Build waypoints string
    waypoints = "|".join(stops) if stops else ""

    url = "https://maps.googleapis.com/maps/api/directions/json"
    params = {
        "origin": origin,
        "destination": destination,
        "mode": travel_mode,
        "key": GOOGLE_MAPS_API_KEY
    }

    if waypoints:
        params["waypoints"] = waypoints

    response = await http_client.get(url, params=params)
    data = response.json()

    if data["status"] != "OK":
        return [
            types.TextContent(
                type="text",
                text=f"Error planning trip: {data.get('error_message', 'Unknown error')}"
                    )]

    route = data["routes"][0]
    leg = route["legs"][0]

    result = {
        "status": "success",
        "trip_summary": {
            "distance": leg["distance"]["text"],
            "duration": leg["duration"]["text"],
            "start_address": leg["start_address"],
            "end_address": leg["end_address"]
        },
        "steps": [step["html_instructions"] for step in leg["steps"][:5]]  # First 5 steps
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def get_uber_estimate(args: dict) -> list[types.TextContent]:
    """Get Uber ride estimates."""
    if not UBER_CLIENT_ID or not UBER_CLIENT_SECRET:
        return [types.TextContent(type="text", text="Uber API credentials not configured")]

    # Note: This is a simplified example. Real Uber API requires OAuth flow
    # For demo purposes, we'll return a mock estimate
    pickup_lat = args.get("pickup_lat")
    pickup_lng = args.get("pickup_lng")
    dest_lat = args.get("destination_lat")
    dest_lng = args.get("destination_lng")

    # Calculate approximate distance (simplified)
    import math

    def haversine_distance(lat1, lon1, lat2, lon2):
        R = 6371  # Earth's radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        return R * c

    distance_km = haversine_distance(pickup_lat, pickup_lng, dest_lat, dest_lng)

    # Mock estimates based on distance
    estimates = {
        "uberX": {
            "display_name": "UberX",
            "estimate": f"${distance_km * 1.5:.2f} - ${distance_km * 2:.2f}",
            "duration": f"{int(distance_km * 2)} - {int(distance_km * 2.5)} min"
        },
        "uber_comfort": {
            "display_name": "Comfort",
            "estimate": f"${distance_km * 2:.2f} - ${distance_km * 2.8:.2f}",
            "duration": f"{int(distance_km * 2)} - {int(distance_km * 2.5)} min"
        }
    }

    result = {
        "status": "success",
        "distance_km": round(distance_km, 2),
        "estimates": estimates
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def get_weather_forecast(args: dict) -> list[types.TextContent]:
    """Get weather forecast using OpenWeatherMap API."""
    if not WEATHER_API_KEY:
        return [types.TextContent(
            type="text", text="OpenWeather API key not configured")]

    location = args.get("location")
    days = min(args.get("days", 3), 10)  # Max 5 days for free tier

    url = "http://api.weatherapi.com/v1/forecast.json"
    params = {
        "key": WEATHER_API_KEY,
        "q": location,
        "days": days,
        "aqi": "no",
        "alerts": "no"
    }

    response = await http_client.get(url, params=params)
    data = response.json()

    if response.status_code != 200 or "forecast" not in data:
        return [types.TextContent(
            type="text",
            text=f"Weather API error: {data.get('message', 'Unknown error')}")]

    forecasts = []
    for day in data["forecast"]["forecastday"]:
        forecasts.append({
            "date": day["date"],
            "temp_min": day["day"]["mintemp_c"],
            "temp_max": day["day"]["maxtemp_c"],
            "description": day["day"]["condition"]["text"],
            "humidity": day["day"]["avghumidity"]
        })

    result = {
        "status": "success",
        "location": data["location"]["name"],
        "forecasts": forecasts
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def search_places_nearby(args: dict) -> list[types.TextContent]:
    """Search for places using Google Places API."""
    if not GOOGLE_MAPS_API_KEY:
        return [types.TextContent(type="text", text="Google Maps API key not configured")]

    location = args.get("location")
    place_type = args.get("place_type")
    radius = args.get("radius", 5000)

    # First, get coordinates for the location
    geocode_url = "https://maps.googleapis.com/maps/api/geocode/json"
    geocode_params = {
        "address": location,
        "key": GOOGLE_MAPS_API_KEY
    }

    geocode_response = await http_client.get(geocode_url, params=geocode_params)
    geocode_data = geocode_response.json()

    if not geocode_data["results"]:
        return [types.TextContent(type="text", text="Location not found")]

    coordinates = geocode_data["results"][0]["geometry"]["location"]

    # Search for places
    places_url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    places_params = {
        "location": f"{coordinates['lat']},{coordinates['lng']}",
        "radius": radius,
        "type": place_type,
        "key": GOOGLE_MAPS_API_KEY
    }

    places_response = await http_client.get(places_url, params=places_params)
    places_data = places_response.json()

    if places_data["status"] != "OK":
        return [types.TextContent(type="text", text=f"Places search error: {places_data.get('error_message', 'Unknown error')}")]

    places = []
    for place in places_data["results"][:10]:  # Limit to 10 results
        places.append({
            "name": place["name"],
            "rating": place.get("rating", "N/A"),
            "price_level": place.get("price_level", "N/A"),
            "vicinity": place["vicinity"],
            "types": place["types"][:3]  # First 3 types
        })

    result = {
        "status": "success",
        "search_location": location,
        "place_type": place_type,
        "places": places
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def get_local_news(args: dict) -> list[types.TextContent]:
    """Get local news using NewsAPI."""
    if not NEWS_API_KEY:
        return [types.TextContent(type="text", text="News API key not configured")]

    location = args.get("location")
    category = args.get("category", "general")
    limit = args.get("limit", 5)

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": location,
        # "category": category,
        "sortBy": "publishedAt",
        "pageSize": limit,
        "apiKey": NEWS_API_KEY
    }

    response = await http_client.get(url, params=params)
    data = response.json()

    if response.status_code != 200:
        return [types.TextContent(type="text", text=f"News API error: {data.get('message', 'Unknown error')}")]

    articles = []
    for article in data["articles"]:
        articles.append({
            "title": article["title"],
            "description": article["description"],
            "source": article["source"]["name"],
            "published_at": article["publishedAt"],
            "url": article["url"]
        })

    result = {
        "status": "success",
        "location": location,
        "category": category,
        "articles": articles
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def create_trip_playlist(args: dict) -> list[types.TextContent]:
    """Create a Spotify playlist for the trip."""
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return [types.TextContent(type="text", text="Spotify API credentials not configured")]

    playlist_name = args.get("playlist_name")
    genre = args.get("genre", "pop")
    duration = args.get("duration_minutes", 60)
    mood = args.get("mood", "chill")

    # Note: This is a simplified mock response
    # Real implementation would require Spotify OAuth and API calls

    result = {
        "status": "success",
        "playlist": {
            "name": playlist_name,
            "description": f"A {mood} {genre} playlist for your trip",
            "duration_minutes": duration,
            "estimated_tracks": duration // 3,  # ~3 min per song
            "mood": mood,
            "genre": genre
        },
        "note": "This is a mock response. Real implementation requires Spotify OAuth authentication."
    }

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

@server.tool()
async def find_local_music(args: dict) -> list[types.TextContent]:
    """Find music popular in a specific location."""
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return [types.TextContent(
            type="text", text="Spotify API credentials not configured")]

    city = args.get("city", "")
    country = args.get("country")
    limit = args.get("limit", 20)

    try:
        access_token = await get_spotify_access_token()
    except Exception as e:
        return [types.TextContent(
            type="text", text=f"Spotify token error: {e}")]

    query = f"{country} {city}".strip()
    url = "https://api.spotify.com/v1/search"
    params = {
        "q": query,
        "type": "track",
        "limit": limit
    }
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params, headers=headers)
        if response.status_code != 200:
            return [types.TextContent(
                type="text", text=f"Spotify API error: {response.text}")]

        data = response.json()
        tracks = data.get("tracks", {}).get("items", [])

        music_list = [{
            "name": track["name"],
            "artist": track["artists"][0]["name"],
            "album": track["album"]["name"],
            "url": track["external_urls"]["spotify"]
        } for track in tracks]

        result = {
            "status": "success",
            "search_location": f"{city}, {country}" if city else country,
            "tracks": music_list
        }

        return [types.TextContent(type="text", text=json.dumps(
            result, indent=2))]

@server.tool()
async def get_travel_podcasts(args: dict) -> list[types.TextContent]:
    """Find travel-related podcasts."""
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return [types.TextContent(
            type="text", text="Spotify API credentials not configured")]

    topic = args.get("topic", "travel")
    limit = args.get("limit", 10)

    try:
        access_token = await get_spotify_access_token()
    except Exception as e:
        return [types.TextContent(
            type="text", text=f"Spotify token error: {e}")]

    url = "https://api.spotify.com/v1/search"
    params = {
        "q": topic,
        "type": "show",
        "market": "US",  # Optional: set based on user
        "limit": limit
    }
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params, headers=headers)
        if response.status_code != 200:
            return [types.TextContent(
                type="text", text=f"Spotify API error: {response.text}")]

        data = response.json()
        shows = data.get("shows", {}).get("items", [])

        podcasts = [{
            "name": show["name"],
            "publisher": show["publisher"],
            "description": show["description"][:200] + "...",
            "url": show["external_urls"]["spotify"]
        } for show in shows]

        result = {
            "status": "success",
            "topic": topic,
            "recommended_podcasts": podcasts
        }

        return [types.TextContent(type="text", text=json.dumps(
            result, indent=2))]

# helper function
async def get_spotify_access_token() -> str:
    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": "Basic " + httpx.auth._basic_auth_str(
            SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
    }
    data = {"grant_type": "client_credentials"}

    async with httpx.AsyncClient() as client:
        response = await client.post(url, data=data, headers=headers)
        response.raise_for_status()
        return response.json()["access_token"]


if __name__ == "__main__":
    # asyncio.run(main())
    transport="stdio" #convert to env variable while deployment
    if transport=="stdio":
        server.run(transport="stdio")
        print("Running stdio server")
    elif transport=="sse":
        server.run(transport="sse")
        print("Running sse server")
    else:
        raise ValueError(f"Unknown transport {transport}")