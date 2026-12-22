"""Offline, source-grounded study packs for AgentX."""
import re


class StudyWorkspace:
    @staticmethod
    def build_pack(topic, document_engine, top_k=8):
        topic = (topic or "").strip()
        if not topic:
            raise ValueError("Topic cannot be empty.")
        if not isinstance(top_k, int) or not 3 <= top_k <= 20:
            raise ValueError("top_k must be between 3 and 20.")

        results = document_engine.search(topic, top_k=top_k)
        points, sources, seen = [], [], set()
        for item in results:
            passage = re.sub(r"\s+", " ", item.get("text", "")).strip()
            if passage and passage.lower() not in seen:
                seen.add(passage.lower())
                points.append(passage)
            source = {"document": item.get("source", "Unknown document"),
                      "page": item.get("page", "?")}
            if source not in sources:
                sources.append(source)

        flashcards = [
            {"question": f"Explain this point in your own words: {point}",
             "answer": point,
             "document": results[i].get("source", "Unknown document"),
             "page": results[i].get("page", "?")}
            for i, point in enumerate(points[:5])
        ]
        practice = [
            {"question": f"What does your study material say about: {topic}?",
             "answer": points[0], "document": sources[0]["document"],
             "page": sources[0]["page"]}
        ] if points else []
        if len(points) > 1:
            practice.append({
                "question": f"Describe another important idea related to {topic}.",
                "answer": points[1], "document": results[1].get("source", "Unknown document"),
                "page": results[1].get("page", "?")})

        return {"topic": topic, "key_points": points[:8],
                "flashcards": flashcards, "practice_questions": practice,
                "revision_plan": [
                    f"Read the key points about {topic} and mark unfamiliar terms.",
                    "Review each flashcard without looking at its answer.",
                    "Answer the practice questions, then check the source passages."],
                "sources": sources}
