"""Local text embeddings. No paid API."""

import hashlib
import re

import numpy as np

from ..project_paths import CACHE

MODEL = "BAAI/bge-small-en-v1.5"  # 384 dimensions, runs on CPU with ONNX Runtime


def _unit(vectors):
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1, norms)


class FastEmbedder:
    """The model is downloaded once into data/cache/models; text never leaves the machine."""

    name = "fastembed"

    def __init__(self, model=MODEL):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=model, cache_dir=str(CACHE / "models"))

    def documents(self, texts):
        return _unit(list(self._model.embed(list(texts))))

    def query(self, text):
        return _unit(list(self._model.query_embed(text)))[0]


class HashingEmbedder:
    """Hashed bag of words. Needs no model files; for tests and offline runs.
    It matches shared words, not meaning."""

    name = "hashing"
    dimensions = 256

    def documents(self, texts):
        vectors = np.zeros((len(texts), self.dimensions), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z0-9+#]+", text.lower()):
                digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
                vectors[row, int.from_bytes(digest, "big") % self.dimensions] += 1
        return _unit(vectors)

    def query(self, text):
        return self.documents([text])[0]


EMBEDDERS = {cls.name: cls for cls in (FastEmbedder, HashingEmbedder)}


def make_embedder(name):
    return EMBEDDERS[name]()
