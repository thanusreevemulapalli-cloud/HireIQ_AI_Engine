
from threading import RLock
from typing import Optional
from contextvars import ContextVar
from contextlib import contextmanager
from collections import OrderedDict

import hashlib
import time

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings, BASE_DIR
from app.utils.logger import logger


class EmbeddingService:
    """
    Shared embedding service for Document Intelligence
    and Interview Intelligence.

    Features:
    - Lazy model loading
    - Thread-safe model inference
    - Request-scoped embedding caching
    - Duplicate text elimination
    - Bounded cache memory
    - Embedding performance statistics

    Candidate embeddings are not retained in a global cache.
    """

    MAX_CACHE_ENTRIES = 256

    def __init__(self):

        self.model_name = settings.EMBEDDING_MODEL
        self.device = settings.EMBEDDING_DEVICE
        self.batch_size = settings.EMBEDDING_BATCH_SIZE
        self.cache_folder = BASE_DIR / "models"

        self._model: Optional[SentenceTransformer] = None
        self._lock = RLock()

        self._request_cache = ContextVar(
            "hireiq_embedding_cache",
            default=None,
        )

        self._loading_time = 0.0

        self._total_requests = 0
        self._total_texts_encoded = 0
        self._total_texts_requested = 0

        self._cache_hits = 0
        self._cache_misses = 0
        self._duplicate_texts_saved = 0

        self._last_error = None

    # ======================================================
    # REQUEST-SCOPED CACHE
    # ======================================================

    @contextmanager
    def request_scope(self):
        """
        Create an isolated cache for one interview request.

        Nested scopes reuse the existing cache.
        The outer scope clears the cache on completion.
        """

        existing_cache = self._request_cache.get()

        if existing_cache is not None:

            yield self

            return

        cache = OrderedDict()

        token = self._request_cache.set(cache)

        try:

            yield self

        finally:

            with self._lock:

                cache.clear()

            self._request_cache.reset(token)

    def _cache_key(
        self,
        text: str,
        normalize: bool,
    ) -> tuple:

        text_hash = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

        return (
            self.model_name,
            self.device,
            normalize,
            text_hash,
        )

    def _store_embedding(
        self,
        cache,
        key,
        embedding,
    ):

        if cache is None:

            return

        cache[key] = np.array(
            embedding,
            dtype=np.float32,
            copy=True,
        )

        cache.move_to_end(key)

        while len(cache) > self.MAX_CACHE_ENTRIES:

            cache.popitem(last=False)

    # ======================================================
    # MODEL LOADING
    # ======================================================

    def load_model(self) -> SentenceTransformer:

        with self._lock:

            if self._model is not None:

                return self._model

            logger.info(
                "Loading embedding model | model=%s | device=%s",
                self.model_name,
                self.device,
            )

            start_time = time.perf_counter()

            try:

                self.cache_folder.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                self._model = SentenceTransformer(
                    self.model_name,
                    device=self.device,
                    cache_folder=str(self.cache_folder),
                )

                self._loading_time = round(
                    time.perf_counter() - start_time,
                    3,
                )

                self._last_error = None

                logger.info(
                    "Embedding model loaded | time=%s seconds",
                    self._loading_time,
                )

                return self._model

            except Exception as exc:

                self._last_error = type(exc).__name__

                logger.error(
                    "Embedding model loading failed | error=%s",
                    self._last_error,
                )

                raise RuntimeError(
                    "Unable to load embedding model"
                ) from exc

    # ======================================================
    # EMBEDDING GENERATION
    # ======================================================

    def encode(
        self,
        texts: list[str] | str,
        normalize: Optional[bool] = None,
    ) -> np.ndarray:

        if isinstance(texts, str):

            texts = [texts]

        if not isinstance(texts, list) or not texts:

            raise ValueError(
                "Texts must be a non-empty list"
            )

        if any(
            not isinstance(text, str)
            or not text.strip()
            for text in texts
        ):

            raise ValueError(
                "All texts must be non-empty strings"
            )

        if normalize is None:

            normalize = settings.NORMALIZE_EMBEDDINGS

        if type(normalize) is not bool:

            raise ValueError(
                "normalize must be a boolean"
            )

        start_time = time.perf_counter()

        with self._lock:

            try:

                cache = self._request_cache.get()

                keys = [
                    self._cache_key(text, normalize)
                    for text in texts
                ]

                resolved = {}

                missing = OrderedDict()

                cache_hits = 0

                duplicate_count = 0

                # ------------------------------------------
                # Resolve cached and duplicate texts
                # ------------------------------------------

                for text, key in zip(texts, keys):

                    if key in resolved or key in missing:

                        duplicate_count += 1

                        continue

                    if cache is not None and key in cache:

                        resolved[key] = cache[key]

                        cache.move_to_end(key)

                        cache_hits += 1

                    else:

                        missing[key] = text

                # ------------------------------------------
                # Encode only missing unique texts
                # ------------------------------------------

                if missing:

                    model = self.load_model()

                    new_embeddings = model.encode(
                        list(missing.values()),
                        batch_size=self.batch_size,
                        normalize_embeddings=normalize,
                        convert_to_numpy=True,
                        show_progress_bar=False,
                    )

                    new_embeddings = np.asarray(
                        new_embeddings,
                        dtype=np.float32,
                    )

                    if (
                        new_embeddings.ndim != 2
                        or new_embeddings.shape[0]
                        != len(missing)
                        or new_embeddings.shape[1] == 0
                    ):

                        raise ValueError(
                            "Unexpected embedding dimensions"
                        )

                    if not np.isfinite(
                        new_embeddings
                    ).all():

                        raise ValueError(
                            "Invalid embedding values detected"
                        )

                    for key, embedding in zip(
                        missing.keys(),
                        new_embeddings,
                    ):

                        resolved[key] = embedding

                        self._store_embedding(
                            cache,
                            key,
                            embedding,
                        )

                # ------------------------------------------
                # Restore original input order
                # ------------------------------------------

                embeddings = np.stack(
                    [
                        resolved[key]
                        for key in keys
                    ],
                    axis=0,
                ).astype(
                    np.float32,
                    copy=False,
                )

                if not np.isfinite(embeddings).all():

                    raise ValueError(
                        "Invalid embedding values detected"
                    )

                # ------------------------------------------
                # Update performance statistics
                # ------------------------------------------

                self._total_requests += 1

                self._total_texts_requested += len(texts)

                self._total_texts_encoded += len(missing)

                self._cache_hits += cache_hits

                if cache is not None:

                    self._cache_misses += len(missing)

                self._duplicate_texts_saved += duplicate_count

                self._last_error = None

                elapsed = round(
                    (
                        time.perf_counter() - start_time
                    ) * 1000,
                    2,
                )

                logger.info(
                    "Embeddings resolved | requested=%s | "
                    "encoded=%s | cache_hits=%s | "
                    "duplicates_saved=%s | latency_ms=%s",
                    len(texts),
                    len(missing),
                    cache_hits,
                    duplicate_count,
                    elapsed,
                )

                return embeddings

            except Exception as exc:

                self._last_error = type(exc).__name__

                logger.error(
                    "Embedding generation failed | error=%s",
                    self._last_error,
                )

                raise RuntimeError(
                    "Embedding generation failed"
                ) from exc

    # ======================================================
    # SIMILARITY CALCULATIONS
    # ======================================================

    def calculate_similarity(
        self,
        text1: str,
        text2: str,
    ) -> float:

        embeddings = self.encode(
            [text1, text2],
            normalize=True,
        )

        similarity = float(
            np.dot(
                embeddings[0],
                embeddings[1],
            )
        )

        return float(
            np.clip(
                similarity,
                -1.0,
                1.0,
            )
        )

    def calculate_similarity_matrix(
        self,
        texts: list[str],
    ) -> np.ndarray:

        embeddings = self.encode(
            texts,
            normalize=True,
        )

        similarity_matrix = (
            embeddings @ embeddings.T
        )

        return np.clip(
            similarity_matrix,
            -1.0,
            1.0,
        )

    # ======================================================
    # CACHE STATISTICS
    # ======================================================

    def get_cache_stats(self) -> dict:

        with self._lock:

            cache = self._request_cache.get()

            total_saved = (
                self._cache_hits
                + self._duplicate_texts_saved
            )

            savings_percentage = (
                round(
                    total_saved
                    / self._total_texts_requested
                    * 100,
                    2,
                )
                if self._total_texts_requested
                else 0.0
            )

            cache_lookups = (
                self._cache_hits
                + self._cache_misses
            )

            cache_hit_rate = (
                round(
                    self._cache_hits
                    / cache_lookups
                    * 100,
                    2,
                )
                if cache_lookups
                else 0.0
            )

            return {
                "scope_active": cache is not None,

                "current_cache_entries": (
                    len(cache)
                    if cache is not None
                    else 0
                ),

                "max_cache_entries": (
                    self.MAX_CACHE_ENTRIES
                ),

                "total_texts_requested": (
                    self._total_texts_requested
                ),

                "total_texts_encoded": (
                    self._total_texts_encoded
                ),

                "cache_hits": self._cache_hits,

                "cache_misses": self._cache_misses,

                "duplicate_texts_saved": (
                    self._duplicate_texts_saved
                ),

                "total_texts_saved": total_saved,

                "cache_hit_rate_percentage": (
                    cache_hit_rate
                ),

                "encoding_savings_percentage": (
                    savings_percentage
                ),
            }

    # ======================================================
    # MODEL INFORMATION
    # ======================================================

    def get_model_info(self) -> dict:

        with self._lock:

            return {
                "model_name": self.model_name,

                "device": self.device,

                "batch_size": self.batch_size,

                "normalize_embeddings": (
                    settings.NORMALIZE_EMBEDDINGS
                ),

                "embedding_dimensions": (
                    self._model
                    .get_sentence_embedding_dimension()
                    if self._model is not None
                    else None
                ),

                "cache_folder": str(
                    self.cache_folder
                ),

                "model_loaded": (
                    self._model is not None
                ),

                "request_cache_enabled": True,

                "max_cache_entries": (
                    self.MAX_CACHE_ENTRIES
                ),
            }

    # ======================================================
    # SERVICE HEALTH
    # ======================================================

    def get_status(self) -> dict:

        with self._lock:

            if self._last_error:

                status = "degraded"

            elif self._model is not None:

                status = "ready"

            else:

                status = "not_loaded"

            return {
                "status": status,

                "model_name": self.model_name,

                "device": self.device,

                "model_loaded": (
                    self._model is not None
                ),

                "loading_time_seconds": (
                    self._loading_time
                ),

                "total_requests": (
                    self._total_requests
                ),

                "total_texts_encoded": (
                    self._total_texts_encoded
                ),

                "last_error": self._last_error,

                "cache_statistics": (
                    self.get_cache_stats()
                ),
            }


# Shared singleton instance
embedding_service = EmbeddingService()
