import time
import torch

from sentence_transformers import SentenceTransformer


print("PyTorch version:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())

print("\nLoading BGE-M3 embedding model...\n")

start_time = time.perf_counter()

model = SentenceTransformer(
    "BAAI/bge-m3",
    device="cpu",
    cache_folder="models",
)

loading_time = time.perf_counter() - start_time

print("Model loaded successfully")
print("Loading time:", round(loading_time, 2), "seconds")


# Sample interview questions

questions = [
    "What is overfitting in machine learning?",
    "Explain the concept of overfitting in ML.",
    "How can you prevent overfitting?",
    "Explain Python decorators.",
    "What is supervised learning?",
    "What is unsupervised learning?",
]


# Generate embeddings

print("\nGenerating embeddings...\n")

start_time = time.perf_counter()

embeddings = model.encode(
    questions,
    normalize_embeddings=True,
    convert_to_numpy=True,
    batch_size=4,
    show_progress_bar=True,
)

encoding_time = time.perf_counter() - start_time

print("\nEmbedding shape:", embeddings.shape)
print("Embedding dimensions:", embeddings.shape[1])
print("Encoding time:", round(encoding_time, 2), "seconds")


# Calculate cosine similarity

similarity_matrix = embeddings @ embeddings.T

print("\nSEMANTIC SIMILARITY RESULTS")
print("=" * 60)

for i in range(len(questions)):

    for j in range(i + 1, len(questions)):

        similarity = float(similarity_matrix[i][j])

        print("\nQuestion 1:", questions[i])
        print("Question 2:", questions[j])
        print("Similarity:", round(similarity, 4))


# Validation tests

assert embeddings.shape == (6, 1024)

assert similarity_matrix[0][1] > similarity_matrix[0][3]

print("\nAll BGE-M3 embedding model assertions passed")