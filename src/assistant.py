import json
import logging
import math
import re
from collections import Counter
from typing import Dict, List, Tuple

from src.recommender import (
    ACOUSTIC_WEIGHT,
    ENERGY_WEIGHT,
    GENRE_WEIGHT,
    MOOD_WEIGHT,
    load_songs,
    recommend_songs,
)

MAX_QUERY_LENGTH = 300
MIN_SIMILARITY = 0.15
LOW_CONFIDENCE = 0.5
STOPWORDS = {
    "a", "an", "and", "the", "to", "for", "of", "in", "on", "with", "me", "my", "i", "im",
    "some", "something", "music", "song", "songs", "play", "want", "need", "like", "while",
    "that", "is", "it", "can", "you", "give", "please", "just", "really", "very", "get", "be",
}

logger = logging.getLogger("vibefinder")


def tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-z&]+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOPWORDS]


def cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[t] * b[t] for t in a if t in b)
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return dot / norm if norm else 0.0


def load_knowledge(path: str) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        docs = json.load(f)
    for doc in docs:
        doc["vector"] = Counter(tokenize(doc["id"] + " " + doc["text"]))
    return docs


def retrieve(query: str, docs: List[Dict], k: int = 3) -> List[Tuple[Dict, float]]:
    q = Counter(tokenize(query))
    scored = [(doc, cosine(q, doc["vector"])) for doc in docs]
    hits = [(doc, sim) for doc, sim in scored if sim >= MIN_SIMILARITY]
    return sorted(hits, key=lambda item: item[1], reverse=True)[:k]


def validate_query(query: str) -> str:
    if query is None or not query.strip():
        raise ValueError("Please describe what you want to listen to.")
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(f"Request is too long (max {MAX_QUERY_LENGTH} characters).")
    if not re.search(r"[a-zA-Z]", query):
        raise ValueError("Request must contain words.")
    return query.strip()


def find_direct(query: str, values: List[str]) -> str:
    text = f" {query.lower()} "
    for value in sorted(values, key=len, reverse=True):
        if f" {value} " in text:
            return value
    return ""


def build_profile(query: str, hits: List[Tuple[Dict, float]], songs: List[Dict]) -> Dict:
    profile = {}
    genre = find_direct(query, list({s["genre"] for s in songs}))
    mood = find_direct(query, list({s["mood"] for s in songs}))
    for doc, _ in hits:
        genre = genre or doc.get("genre", "")
        mood = mood or doc.get("mood", "")
        if "likes_acoustic" in doc and "likes_acoustic" not in profile:
            profile["likes_acoustic"] = doc["likes_acoustic"]
    if genre:
        profile["genre"] = genre
    if mood:
        profile["mood"] = mood
    weighted = [(doc["energy"], sim) for doc, sim in hits if "energy" in doc]
    if weighted:
        profile["energy"] = round(sum(e * s for e, s in weighted) / sum(s for _, s in weighted), 2)
    else:
        matches = [s["energy"] for s in songs if s["genre"] == genre or s["mood"] == mood]
        if matches:
            profile["energy"] = round(sum(matches) / len(matches), 2)
    return profile


def max_score(profile: Dict) -> float:
    total = 0.0
    total += GENRE_WEIGHT if "genre" in profile else 0
    total += MOOD_WEIGHT if "mood" in profile else 0
    total += ENERGY_WEIGHT if "energy" in profile else 0
    total += ACOUSTIC_WEIGHT if "likes_acoustic" in profile else 0
    return total


def score_confidence(query: str, hits: List[Tuple[Dict, float]], profile: Dict, top_score: float, songs: List[Dict]) -> float:
    direct = find_direct(query, list({s["genre"] for s in songs} | {s["mood"] for s in songs}))
    retrieval = 1.0 if direct else min(1.0, hits[0][1] * 2) if hits else 0.0
    match = top_score / max_score(profile) if max_score(profile) else 0.0
    return round((retrieval + match) / 2, 2)


def compose_answer(query: str, hits: List[Tuple[Dict, float]], profile: Dict, recs: List[Tuple[Dict, float, str]], confidence: float) -> str:
    vibes = ", ".join(f"{doc['id']} ({sim:.2f})" for doc, sim in hits) or "direct keyword match"
    target = ", ".join(f"{k}={v}" for k, v in profile.items())
    lines = [f"You asked for: \"{query}\"", f"Matched vibes: {vibes}", f"Built profile: {target}"]
    lines.append("Top picks:")
    for i, (song, score, reasons) in enumerate(recs, 1):
        lines.append(f"  {i}. {song['title']} by {song['artist']} [{song['genre']}/{song['mood']}] score {score:.2f} - {reasons}")
    lines.append(f"Confidence: {confidence:.2f}")
    if confidence < LOW_CONFIDENCE:
        lines.append("Warning: low confidence. Try naming a genre, mood, or activity.")
    return "\n".join(lines)


class MusicAssistant:
    def __init__(self, songs_path: str = "data/songs.csv", knowledge_path: str = "data/knowledge.json"):
        self.songs = load_songs(songs_path)
        self.docs = load_knowledge(knowledge_path) if knowledge_path else []
        logger.info("Loaded %d songs and %d knowledge docs", len(self.songs), len(self.docs))

    def ask(self, query: str, k: int = 5) -> Dict:
        try:
            query = validate_query(query)
        except ValueError as err:
            logger.warning("Rejected input %r: %s", query, err)
            return {"ok": False, "error": str(err), "confidence": 0.0, "recommendations": []}

        hits = retrieve(query, self.docs)
        profile = build_profile(query, hits, self.songs)
        logger.info("Query=%r retrieved=%s profile=%s", query, [(d["id"], round(s, 2)) for d, s in hits], profile)

        if "genre" not in profile and "mood" not in profile:
            message = "I couldn't connect that request to any genre, mood, or activity. Try something like 'chill music for studying'."
            logger.warning("No retrieval match for %r", query)
            return {"ok": False, "error": message, "confidence": 0.0, "recommendations": []}

        recs = recommend_songs(profile, self.songs, k)
        confidence = score_confidence(query, hits, profile, recs[0][1], self.songs)
        if confidence < LOW_CONFIDENCE:
            logger.warning("Low confidence %.2f for %r", confidence, query)
        logger.info("Top pick=%s confidence=%.2f", recs[0][0]["title"], confidence)
        return {
            "ok": True,
            "profile": profile,
            "sources": [doc["id"] for doc, _ in hits],
            "recommendations": recs,
            "confidence": confidence,
            "answer": compose_answer(query, hits, profile, recs, confidence),
        }
