"""Avaliador de similaridade semântica.

Estratégia de duas camadas:
- Se `sentence-transformers` estiver instalado, usa embeddings locais (offline,
  grátis) — cosseno entre resposta e `value` de referência.
- Caso contrário, cai para similaridade léxica (Jaccard de tokens + razão de
  sequência), que não exige nenhuma dependência pesada.

Isso mantém o projeto instalável em segundos e ainda dá um sinal semântico útil,
com caminho claro de upgrade documentado no README.
"""

from __future__ import annotations

import difflib
import re

from evalsuite.models import EvaluatorResult, EvaluatorSpec, EvaluatorType, ProviderResponse

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


def _lexical_similarity(a: str, b: str) -> float:
    """Média entre Jaccard de tokens e razão de sequência — barato e sem deps."""
    ta, tb = _tokens(a), _tokens(b)
    jaccard = len(ta & tb) / len(ta | tb) if (ta | tb) else 0.0
    ratio = difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()
    return (jaccard + ratio) / 2.0


def _embedding_similarity(a: str, b: str) -> float | None:
    """Cosseno via sentence-transformers, se disponível. Senão None."""
    try:
        from sentence_transformers import SentenceTransformer, util
    except ImportError:
        return None
    model = SentenceTransformer("all-MiniLM-L6-v2")  # baixado uma vez, roda local
    emb = model.encode([a, b], convert_to_tensor=True, normalize_embeddings=True)
    return float(util.cos_sim(emb[0], emb[1]).item())


class SemanticEvaluator:
    """Passa se a similaridade com `value` atinge `threshold`."""

    async def evaluate(
        self, response: ProviderResponse, spec: EvaluatorSpec
    ) -> EvaluatorResult:
        assert spec.value is not None
        sim = _embedding_similarity(response.text, spec.value)
        backend = "embeddings"
        if sim is None:
            sim = _lexical_similarity(response.text, spec.value)
            backend = "léxico(fallback)"
        # Normaliza cosseno [-1,1] -> [0,1] quando vier de embeddings.
        score = max(0.0, min(1.0, (sim + 1) / 2 if backend == "embeddings" else sim))
        passed = score >= spec.threshold
        return EvaluatorResult(
            type=EvaluatorType.SEMANTIC,
            passed=passed,
            score=score,
            weight=spec.weight,
            detail=f"similaridade={score:.2f} (>= {spec.threshold:.2f}?) via {backend}",
        )
