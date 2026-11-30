from functools import lru_cache
from pathlib import Path

import chromadb
from fastembed import TextEmbedding

from app.services.pokemon_service import TYPE_NAMES, load_pokemon


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "chroma"
COLLECTION_NAME = "pokemon_ko"
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class PokemonVectorStore:
    def __init__(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(DATA_DIR))
        self.embedding_model = TextEmbedding(model_name=EMBEDDING_MODEL)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )
        self.index_pokemon()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [
            [float(value) for value in embedding]
            for embedding in self.embedding_model.embed(texts)
        ]

    def index_pokemon(self) -> None:
        pokemon_list = load_pokemon()
        current_ids = {pokemon["id"] for pokemon in pokemon_list}
        existing = self.collection.get(include=["documents", "metadatas"])
        existing_ids = set(existing["ids"])
        stale_ids = existing_ids - current_ids
        if stale_ids:
            self.collection.delete(ids=sorted(stale_ids))

        documents_by_id = {
            pokemon["id"]: (
                f"{pokemon['name_ko']} ({pokemon['name_en']}; {pokemon['name_ja']}). "
                f"도감 번호 {pokemon['number']}. "
                f"타입: {', '.join(pokemon['types'])} ({', '.join(pokemon['types_en'])}). "
                f"한국어 설명: {pokemon['description_ko']} "
                f"영어 원문 설명: {pokemon['description']} "
                f"분류: {pokemon['species_ko']} ({pokemon['species_en']}). "
                f"키 {pokemon['height']}, 몸무게 {pokemon['weight']}. "
                f"특성: {', '.join(pokemon['abilities_ko'])} "
                f"({', '.join(pokemon['abilities'])})."
            )
            for pokemon in pokemon_list
        }
        metadatas_by_id = {
            pokemon["id"]: {
                "number": pokemon["number"],
                "id": pokemon["id"],
                "slug": pokemon["slug"],
                "name_ko": pokemon["name_ko"],
                "name_en": pokemon["name_en"],
                "name_ja": pokemon["name_ja"],
                "types": ", ".join(pokemon["types"]),
                "types_en": ", ".join(pokemon["types_en"]),
                "region": pokemon["region"],
                "generation": pokemon["generation"],
                "image": pokemon["image"],
                "description_ko": pokemon["description_ko"],
                "species_ko": pokemon["species_ko"],
                "abilities_ko": ", ".join(pokemon["abilities_ko"]),
            }
            for pokemon in pokemon_list
        }
        existing_documents = dict(zip(existing["ids"], existing["documents"] or []))
        existing_metadatas = dict(zip(existing["ids"], existing["metadatas"] or []))
        changed_ids = [
            pokemon["id"]
            for pokemon in pokemon_list
            if existing_documents.get(pokemon["id"]) != documents_by_id[pokemon["id"]]
            or existing_metadatas.get(pokemon["id"]) != metadatas_by_id[pokemon["id"]]
        ]
        if not changed_ids:
            return

        documents = [documents_by_id[pokemon_id] for pokemon_id in changed_ids]
        self.collection.upsert(
            ids=changed_ids,
            documents=documents,
            embeddings=self.embed(documents),
            metadatas=[metadatas_by_id[pokemon_id] for pokemon_id in changed_ids],
        )

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if not query.strip():
            return []
        if not 1 <= limit <= 20:
            raise ValueError("검색 결과 개수는 1에서 20 사이여야 합니다.")

        query_lower = query.strip().casefold()
        pokemon_list = load_pokemon()
        exact_ids = []
        type_ids = []
        for pokemon in pokemon_list:
            names = (
                pokemon["name_ko"],
                pokemon["name_en"],
                pokemon["name_ja"],
                pokemon["name_zh"],
                pokemon["name_fr"],
                pokemon["slug"],
                pokemon["id"],
            )
            if any(query_lower == name.casefold() for name in names if name):
                exact_ids.append(pokemon["id"])

        matching_types = [
            english
            for english, korean in TYPE_NAMES.items()
            if english.casefold() in query_lower or korean in query_lower
        ]
        if matching_types:
            type_ids = [
                pokemon["id"]
                for pokemon in pokemon_list
                if any(item_type in pokemon["types_en"] for item_type in matching_types)
                and pokemon["id"] not in exact_ids
            ]

        prioritized_ids = (exact_ids + type_ids)[:limit]
        result = self.collection.query(
            query_embeddings=self.embed([query]),
            n_results=min(max(limit * 3, limit), self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        documents = result["documents"]
        metadatas = result["metadatas"]
        distances = result["distances"]
        if documents is None or metadatas is None or distances is None:
            raise RuntimeError("ChromaDB 검색 결과에 문서, 메타데이터 또는 거리가 없습니다.")

        matches = []
        for document, metadata, distance in zip(
            documents[0],
            metadatas[0],
            distances[0],
        ):
            matches.append(
                {
                    **metadata,
                    "document": document,
                    "similarity": round(max(0.0, 1.0 - distance), 3),
                    "match_type": "similar",
                }
            )

        if not prioritized_ids:
            return matches[:limit]

        prioritized = self.collection.get(
            ids=prioritized_ids,
            include=["documents", "metadatas"],
        )
        labels = {
            pokemon_id: "name"
            for pokemon_id in exact_ids
        }
        labels.update({pokemon_id: "type" for pokemon_id in type_ids})
        priority_matches = [
            {
                **metadata,
                "document": document,
                "similarity": 1.0,
                "match_type": labels[pokemon_id],
            }
            for pokemon_id, document, metadata in zip(
                prioritized["ids"],
                prioritized["documents"] or [],
                prioritized["metadatas"] or [],
            )
        ]
        priority_id_set = set(prioritized_ids)
        return (priority_matches + [match for match in matches if match["id"] not in priority_id_set])[:limit]


@lru_cache(maxsize=1)
def get_vector_store() -> PokemonVectorStore:
    return PokemonVectorStore()
