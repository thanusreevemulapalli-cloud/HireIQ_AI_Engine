import json
import numpy as np

from app.core.embedding_service import embedding_service


print("=" * 60)
print("SHARED EMBEDDING SERVICE TEST")
print("=" * 60)


# Test 1: Initial status

print("\n1. INITIAL STATUS")

initial_status = embedding_service.get_status()

print(json.dumps(initial_status, indent=4))

assert initial_status["model_loaded"] is False


# Test 2: Generate embeddings

print("\n2. EMBEDDING GENERATION")

questions = [
    "What is overfitting in machine learning?",
    "Explain the concept of overfitting in ML.",
    "How can you prevent overfitting?",
    "Explain Python decorators.",
    "What is supervised learning?",
    "What is unsupervised learning?",
]

embeddings = embedding_service.encode(
    questions,
    normalize=True,
)

print("Embedding shape:", embeddings.shape)
print("Embedding dtype:", embeddings.dtype)

assert embeddings.shape == (6, 1024)
assert np.isfinite(embeddings).all()

norms = np.linalg.norm(embeddings, axis=1)

assert np.allclose(norms, 1.0, atol=1e-5)

print("Embedding generation: PASSED")


# Test 3: Singleton model reuse

print("\n3. MODEL REUSE")

model1 = embedding_service.load_model()
model2 = embedding_service.load_model()

assert model1 is model2

print("Singleton model reuse: PASSED")


# Test 4: Semantic similarity

print("\n4. SEMANTIC SIMILARITY")

duplicate_similarity = embedding_service.calculate_similarity(
    questions[0],
    questions[1],
)

different_similarity = embedding_service.calculate_similarity(
    questions[0],
    questions[3],
)

related_similarity = embedding_service.calculate_similarity(
    questions[4],
    questions[5],
)

print(
    "Duplicate questions:",
    round(duplicate_similarity, 4),
)

print(
    "Different questions:",
    round(different_similarity, 4),
)

print(
    "Related but distinct questions:",
    round(related_similarity, 4),
)

assert duplicate_similarity > different_similarity

print("Semantic similarity: PASSED")


# Test 5: Similarity matrix

print("\n5. SIMILARITY MATRIX")

matrix = embedding_service.calculate_similarity_matrix(
    questions
)

print(np.round(matrix, 4))

assert matrix.shape == (6, 6)

assert np.allclose(
    matrix,
    matrix.T,
    atol=1e-5,
)

assert np.allclose(
    np.diag(matrix),
    1.0,
    atol=1e-5,
)

print("Similarity matrix: PASSED")


# Test 6: Invalid input handling

print("\n6. INVALID INPUT HANDLING")

invalid_inputs = [
    [],
    "",
    [" "],
    [123],
    ["Valid text", ""],
]

for invalid_input in invalid_inputs:

    try:

        embedding_service.encode(invalid_input)

    except ValueError:

        print("Rejected invalid input:", invalid_input)

    else:

        raise AssertionError(
            "Invalid input was accepted"
        )

print("Input validation: PASSED")


# Test 7: Model information

print("\n7. MODEL INFORMATION")

model_info = embedding_service.get_model_info()

print(json.dumps(model_info, indent=4))

assert model_info["model_loaded"] is True

assert model_info["embedding_dimensions"] == 1024


# Test 8: Final service status

print("\n8. FINAL SERVICE STATUS")

status = embedding_service.get_status()

print(json.dumps(status, indent=4))

assert status["status"] == "ready"

assert status["model_loaded"] is True

assert status["total_requests"] == 5

assert status["total_texts_encoded"] == 18

assert status["last_error"] is None


print("\n" + "=" * 60)
print("All Shared Embedding Service assertions passed")
print("=" * 60)