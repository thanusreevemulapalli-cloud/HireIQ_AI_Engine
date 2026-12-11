
import json
import time
from pathlib import Path

from test_ai_api import client, HEADERS, request_data


def test_live_generation():

    print("=" * 60)
    print("HIREIQ - LIVE AI API TEST")
    print("=" * 60)

    print("\nSending live interview generation request...")
    print("This may take a few minutes.\n")

    start_time = time.perf_counter()

    response = client.post(
        "/api/v1/interview/generate",
        headers=HEADERS,
        json={
            "request": request_data,
            "auto_regenerate_duplicates": True,
            "enrich_reference_answers": True
        }
    )

    elapsed = time.perf_counter() - start_time

    print(f"HTTP Status: {response.status_code}")
    print(f"Response Time: {elapsed:.2f} seconds")

    data = response.json()

    output_path = Path("live_ai_api_output.json")

    output_path.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Response saved: {output_path}")

    assert response.status_code == 200, "API request failed"
    assert data["success"], "Interview generation failed"
    assert data["total_questions"] == 2, "Incorrect question count"
    assert len(data["questions"]) == 2
    assert data["difficulty_distribution"] == {
        "easy": 1,
        "medium": 1,
        "hard": 0
    }
    assert data["providers_used"], "No provider recorded"

    print("\nGENERATION SUMMARY")
    print("-" * 60)

    print("Status:", data["status"])
    print("Approval Status:", data["approval_status"])
    print("Total Questions:", data["total_questions"])
    print("Providers Used:", data["providers_used"])
    print(
        "Tokens:",
        data.get("generation_and_regeneration_tokens")
    )

    print("\nGENERATED QUESTIONS")
    print("-" * 60)

    for index, question in enumerate(data["questions"], 1):

        print(f"\nQuestion {index}")
        print("Difficulty:", question["difficulty"])
        print("Domain:", question["domain"])
        print("Question:", question["question"])
        print("Reference Answer:", question["reference_answer"])

        assert question["reference_answer"], (
            "Missing reference answer"
        )

    print("\nWarnings:", data.get("warnings", []))
    print("Errors:", data.get("errors", []))

    print("\n" + "=" * 60)
    print("LIVE AI API TEST PASSED")
    print("=" * 60)


if __name__ == "__main__":
    test_live_generation()
