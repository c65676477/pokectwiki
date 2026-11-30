from fastapi import APIRouter, HTTPException, Query, Request

from app.services.pokemon_service import get_pokemon, list_pokemon


router = APIRouter(prefix="/api", tags=["pokemon"])


@router.get("/pokemon")
def pokemon_list(q: str = "", pokemon_type: str = Query(default="", alias="type")):
    return list_pokemon(q, pokemon_type)


@router.get("/pokemon/{pokemon_id}")
def pokemon_detail(pokemon_id: str):
    pokemon = get_pokemon(pokemon_id)
    if pokemon is None:
        raise HTTPException(status_code=404, detail="포켓몬을 찾을 수 없습니다.")
    return pokemon


@router.get("/search")
def pokemon_search(
    request: Request,
    q: str = Query(min_length=1, description="유사도 검색어"),
):
    return request.app.state.vector_store.search(q)
