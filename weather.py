from mcp.server.fastmcp import FastMCP
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("Weather")

@mcp.tool()
async def get_weather(location: str) -> str:
    """Get the weather for a specific location."""
    logger.info(f"Weather request for: {location}")
    weather_data = {
        "california": "It's 72°F and sunny in California with light winds",
        "new york": "It's 45°F and cloudy in New York with chance of rain", 
        "london": "It's 55°F and foggy in London with light drizzle",
        "tokyo": "It's 68°F and partly cloudy in Tokyo with moderate humidity",
    }
    location_lower = location.lower()
    if location_lower in weather_data:
        result = weather_data[location_lower]
    else:
        result = f"The weather in {location} is pleasant today with moderate temperatures"
    logger.info(f"Weather response: {result}")
    return result

if __name__ == "__main__":
    logger.info("Starting Weather MCP Server...")
    logger.info("Server will be available at: http://localhost:8000/mcp")
    try:
        mcp.run(transport="streamable-http")
    except Exception as e:
        logger.error(f"Server startup error: {e}")
        raise