from mcp.server.fastmcp import FastMCP

from app.services.pokemon_service import get_pokemon, list_types
from app.services.vector_store import get_vector_store


mcp = FastMCP("Pokemon Wiki", streamable_http_path="/")


@mcp.tool()
def search_pokemon(query: str, limit: int = 5) -> list[dict]:
    """Search the Korean Pokemon encyclopedia by meaning or description."""
    return get_vector_store().search(query, limit)


@mcp.tool()
def get_pokemon_details(pokemon_id: str) -> dict:
    """Get a Pokemon entry by its Pokedex number, English name, or URL slug."""
    pokemon = get_pokemon(pokemon_id)
    if pokemon is None:
        return {"error": f"Pokemon not found: {pokemon_id}"}
    return pokemon


@mcp.tool()
def list_pokemon_types() -> list[str]:
    """List the Pokemon types available in the encyclopedia."""
    return list_types()
