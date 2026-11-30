import json
import re
from functools import lru_cache
from pathlib import Path


DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "pokedex.json"
KOREAN_NAMES_FILE = Path(__file__).resolve().parents[1] / "data" / "pokemon_names_ko.json"
KOREAN_SPECIES_FILE = Path(__file__).resolve().parents[1] / "data" / "pokemon_species_ko.json"
KOREAN_ABILITIES_FILE = Path(__file__).resolve().parents[1] / "data" / "pokemon_abilities_ko.json"
PAGE_SIZE = 32

TYPE_NAMES = {
    "Bug": "벌레",
    "Dark": "악",
    "Dragon": "드래곤",
    "Electric": "전기",
    "Fairy": "페어리",
    "Fighting": "격투",
    "Fire": "불꽃",
    "Flying": "비행",
    "Ghost": "고스트",
    "Grass": "풀",
    "Ground": "땅",
    "Ice": "얼음",
    "Normal": "노말",
    "Poison": "독",
    "Psychic": "에스퍼",
    "Rock": "바위",
    "Steel": "강철",
    "Water": "물",
}

STAT_NAMES = {
    "HP": "체력",
    "Attack": "공격",
    "Defense": "방어",
    "Sp. Attack": "특수공격",
    "Sp. Defense": "특수방어",
    "Speed": "스피드",
}

GENERATION_RANGES = (
    (151, "관동지방"),
    (251, "성도지방"),
    (386, "호연지방"),
    (493, "신오지방"),
    (649, "하나지방"),
    (721, "칼로스지방"),
    (809, "알로라지방"),
    (898, "가라르지방"),
)


def _pokemon_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")


@lru_cache(maxsize=1)
def load_korean_names() -> dict[int, str]:
    with KOREAN_NAMES_FILE.open(encoding="utf-8") as file:
        return {int(number): name for number, name in json.load(file).items()}


@lru_cache(maxsize=1)
def load_korean_species() -> dict[int, dict[str, str]]:
    with KOREAN_SPECIES_FILE.open(encoding="utf-8") as file:
        return {int(number): info for number, info in json.load(file).items()}


@lru_cache(maxsize=1)
def load_korean_abilities() -> dict[str, str]:
    with KOREAN_ABILITIES_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def _korean_description(
    number: int,
    region: str,
    types: list[str],
    profile: dict,
    base: dict,
) -> str:
    type_text = "·".join(types) if types else "미상"
    stats = base.items()
    highest_value = max((value for _, value in stats), default=0)
    highest_stats = [
        STAT_NAMES.get(stat, stat)
        for stat, value in base.items()
        if value == highest_value
    ]
    stat_text = "·".join(highest_stats) if highest_stats else "정보 없음"
    height = profile.get("height", "정보 없음")
    weight = profile.get("weight", "정보 없음")
    return (
        f"도감 번호 {number:03d}번. {region}에서 만날 수 있는 "
        f"{type_text} 타입 포켓몬입니다. 키는 {height}, 몸무게는 {weight}이며 "
        f"가장 높은 기본 능력치는 {stat_text}입니다."
    )


@lru_cache(maxsize=1)
def load_pokemon() -> list[dict]:
    with DATA_FILE.open(encoding="utf-8") as file:
        source = json.load(file)

    pokemon_by_id: dict[str, dict] = {str(item["id"]): item for item in source}
    korean_names = load_korean_names()
    korean_species = load_korean_species()
    korean_abilities = load_korean_abilities()
    pokemon_list = []
    for item in source:
        number = int(item["id"])
        english_name = item["name"]["english"]
        profile = item.get("profile", {})
        image = item.get("image", {})
        generation, region = next(
            (generation, region)
            for generation, (last_number, region) in enumerate(GENERATION_RANGES, start=1)
            if number <= last_number
        )
        evolutions = []
        evolution = item.get("evolution", {})
        for relation in ([evolution.get("prev")] if evolution.get("prev") else []) + evolution.get("next", []):
            if not relation:
                continue
            related_id = str(relation[0])
            related = pokemon_by_id.get(related_id)
            if related:
                evolutions.append(
                    {
                        "id": related_id,
                        "name": korean_names.get(int(related_id), related["name"]["english"]),
                        "condition": relation[1] if len(relation) > 1 else "",
                    }
                )

        pokemon_list.append(
            {
                "id": str(number),
                "slug": _pokemon_slug(english_name),
                "number": number,
                "name_ko": korean_names.get(number, english_name),
                "name_en": english_name,
                "name_ja": item["name"].get("japanese", ""),
                "name_zh": item["name"].get("chinese", ""),
                "name_fr": item["name"].get("french", ""),
                "types": [TYPE_NAMES.get(value, value) for value in item.get("type", [])],
                "types_en": item.get("type", []),
                "region": region,
                "generation": generation,
                "description": item.get("description", ""),
                "description_ko": _korean_description(
                    number,
                    region,
                    [TYPE_NAMES.get(value, value) for value in item.get("type", [])],
                    profile,
                    item.get("base", {}),
                ),
                "species": korean_species.get(number, {}).get("classification", item.get("species", "")),
                "species_ko": korean_species.get(number, {}).get("classification", item.get("species", "")),
                "species_en": item.get("species", ""),
                "height": profile.get("height", "-"),
                "weight": profile.get("weight", "-"),
                "abilities": [ability[0] for ability in profile.get("ability", [])],
                "abilities_ko": [
                    korean_abilities.get(ability[0], ability[0])
                    for ability in profile.get("ability", [])
                ],
                "base": item.get("base", {}),
                "base_ko": [
                    {
                        "name": STAT_NAMES.get(stat, stat),
                        "value": value,
                    }
                    for stat, value in item.get("base", {}).items()
                ],
                "evolutions": evolutions,
                "image": image.get("thumbnail") or image.get("sprite", ""),
            }
        )
    return pokemon_list


def list_pokemon(query: str = "", pokemon_type: str = "") -> list[dict]:
    normalized_query = query.strip().casefold()
    normalized_type = pokemon_type.strip()
    results = []

    for pokemon in load_pokemon():
        names = (
            pokemon["name_ko"],
            pokemon["name_en"],
            pokemon["name_ja"],
            pokemon["name_zh"],
            pokemon["name_fr"],
        )
        name_matches = (
            not normalized_query
            or any(normalized_query in name.casefold() for name in names if name)
            or any(
                normalized_query in item_type.casefold()
                for item_type in pokemon["types"] + pokemon["types_en"]
            )
            or str(pokemon["number"]) == normalized_query
        )
        type_matches = (
            not normalized_type
            or normalized_type in pokemon["types"]
            or normalized_type in pokemon["types_en"]
        )
        if name_matches and type_matches:
            results.append(pokemon)
    return results


def get_pokemon(pokemon_id: str) -> dict | None:
    lookup = pokemon_id.strip().casefold()
    if lookup.isdecimal():
        lookup = str(int(lookup))
    for pokemon in load_pokemon():
        if pokemon["id"] == lookup or pokemon["slug"] == lookup:
            return pokemon
    return None


def list_types() -> list[str]:
    return sorted({pokemon_type for pokemon in load_pokemon() for pokemon_type in pokemon["types"]})


def get_page(items: list[dict], page: int, page_size: int = PAGE_SIZE) -> dict:
    total = len(items)
    page_count = max(1, (total + page_size - 1) // page_size)
    current_page = min(max(page, 1), page_count)
    start = (current_page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": current_page,
        "page_count": page_count,
        "total": total,
    }
