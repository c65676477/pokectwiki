from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.services.pokemon_service import get_page, get_pokemon, list_pokemon, list_types


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    q: str = "",
    pokemon_type: str = Query(default="", alias="type"),
    page: int = Query(default=1, ge=1),
):
    page_data = get_page(list_pokemon(q, pokemon_type), page)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "pokemon": page_data["items"],
            "query": q,
            "selected_type": pokemon_type,
            "types": list_types(),
            "page": page_data["page"],
            "page_count": page_data["page_count"],
            "total": page_data["total"],
        },
    )


@router.get("/pokemon/{pokemon_id}", response_class=HTMLResponse)
def pokemon_detail(request: Request, pokemon_id: str):
    pokemon = get_pokemon(pokemon_id)
    if pokemon is None:
        raise HTTPException(status_code=404, detail="포켓몬을 찾을 수 없습니다.")
    return templates.TemplateResponse(
        request=request,
        name="detail.html",
        context={"pokemon": pokemon},
    )


@router.get("/search", response_class=HTMLResponse)
def semantic_search(request: Request, q: str = Query(min_length=1, max_length=200)):
    vector_store = request.app.state.vector_store
    results = vector_store.search(q)
    return templates.TemplateResponse(
        request=request,
        name="search.html",
        context={"query": q, "results": results},
    )
