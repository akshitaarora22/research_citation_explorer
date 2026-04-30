from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

import requests

from src.utils.cache import JsonCache

logger = logging.getLogger(__name__)


class SemanticScholarClient:
    BASE_URL = "https://api.semanticscholar.org/graph/v1"
    # Include richer reference sub-fields for better graph population

    DEFAULT_FIELDS = (
        "paperId,title,authors,year,abstract,venue,url,citationCount,externalIds,"
        "references.paperId,references.title,references.externalIds,references.year,"
        "references.authors,references.citationCount,"
        "citations.paperId,citations.title,citations.externalIds,citations.year,"
        "citations.authors,citations.citationCount"
    )

    def __init__(
        self,
        cache_path: str | Path,
        timeout: int = 30,
        api_key: str | None = None,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ) -> None:
        self.cache = JsonCache(cache_path)
        self.timeout = timeout
        self.api_key = api_key
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._session = requests.Session()
        if api_key:
            self._session.headers["x-api-key"] = api_key

    @staticmethod
    def normalize_paper_identifier(paper_id: str) -> str:
        """Strip URL wrappers and return the bare identifier."""
        normalized = paper_id.strip()
        lowered = normalized.lower()

        doi_prefixes = ("https://doi.org/", "http://doi.org/", "doi.org/")
        for prefix in doi_prefixes:
            if lowered.startswith(prefix):
                return normalized[len(prefix):].strip()

        arxiv_url_prefixes = ("https://arxiv.org/abs/", "http://arxiv.org/abs/", "arxiv:",)
        for prefix in arxiv_url_prefixes:
            if lowered.startswith(prefix):
                return normalized[len(prefix):].strip()

        return normalized

    @staticmethod
    def build_s2_identifier(paper_id: str) -> str:
        """
        Convert any user-supplied identifier to the form the S2 API expects.

        Semantic Scholar supports these prefixes on its /paper/{id} endpoint:
          DOI:   – for DOIs (start with '10.')
          ARXIV: – for arXiv IDs
          MAG:   – Microsoft Academic Graph
          ACL:   – ACL Anthology
          PUBMED: / PMID: – PubMed
          (no prefix) – 40-char hex S2 paper IDs

        The most common user error is supplying a bare DOI like
        '10.48550/arXiv.1706.03762' without the 'DOI:' prefix, which causes
        S2 to return 404 because it looks like a malformed path segment.
        """
        bare = SemanticScholarClient.normalize_paper_identifier(paper_id)
        lowered = bare.lower()

        # Already has a recognised prefix → use as-is
        known_prefixes = ("doi:", "arxiv:", "mag:", "acl:", "pubmed:", "pmid:", "url:")
        if any(lowered.startswith(p) for p in known_prefixes):
            return bare

        # 40-char hex → native S2 paper ID, no prefix needed
        if len(bare) == 40 and re.fullmatch(r"[0-9a-fA-F]{40}", bare):
            return bare

        # DOI starts with '10.' (the DOI namespace prefix)
        if bare.startswith("10."):
            return f"DOI:{bare}"

        # arXiv new-style: YYMM.NNNNN[vN]
        if re.fullmatch(r"\d{4}\.\d{4,5}(v\d+)?", bare):
            return f"ARXIV:{bare}"

        # arXiv old-style: category/YYMMNNN[vN]
        if re.fullmatch(r"[a-z\-]+(\.[A-Z]{2})?/\d{7}(v\d+)?", bare):
            return f"ARXIV:{bare}"

        # Fall back to bare string (S2 will return 404 if it cannot resolve)
        return bare

    def _get_with_retry(self, url: str, params: dict) -> requests.Response | None:
        """GET with exponential-backoff retry on 429 / 5xx / transient errors."""
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._session.get(url, params=params, timeout=self.timeout)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
                logger.error("Network error on attempt %d/%d: %s", attempt, self.max_retries, exc)
                if attempt == self.max_retries:
                    return None
                time.sleep(self.retry_delay * attempt)
                continue

            if response.status_code == 200:
                return response

            if response.status_code == 429:
                wait = self.retry_delay * (2 ** (attempt - 1))
                logger.warning(
                    "Rate-limited (429). Waiting %.1fs before retry %d/%d…",
                    wait, attempt, self.max_retries,
                )
                time.sleep(wait)
                continue

            if response.status_code >= 500:
                logger.warning(
                    "Server error %d on attempt %d/%d.",
                    response.status_code, attempt, self.max_retries,
                )
                time.sleep(self.retry_delay * attempt)
                continue

            # 4xx (other than 429) – not worth retrying
            logger.error(
                "HTTP %d for %s — %s",
                response.status_code, url, response.text[:300],
            )
            return response

        return None

    def fetch_paper(self, paper_id: str, fields: str | None = None) -> dict[str, Any] | None:
        """Fetch a single paper, using the on-disk cache when available."""
        normalized_id = self.normalize_paper_identifier(paper_id)
        s2_id = self.build_s2_identifier(paper_id)

        # Check cache under both bare key and S2-prefixed key
        for cache_key in (normalized_id, s2_id):
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug("Cache hit for '%s'", cache_key)
                return cached

        url = f"{self.BASE_URL}/paper/{s2_id}"
        params = {"fields": fields or self.DEFAULT_FIELDS}
        logger.info("Fetching paper via S2 ID '%s': %s", s2_id, url)

        response = self._get_with_retry(url, params)
        if response is None or response.status_code != 200:
            logger.warning(
                "Could not fetch paper '%s' (s2_id='%s'). "
                "Check that the identifier is correct.",
                paper_id, s2_id,
            )
            return None

        data = response.json()
        if not data.get("paperId"):
            logger.warning("API returned data without paperId for '%s'", paper_id)
            return None

        # Cache under bare key AND canonical S2 ID so future lookups hit
        self.cache.set(normalized_id, data)
        canonical = data["paperId"]
        if canonical != normalized_id:
            self.cache.set(canonical, data)

        return data

    def search_papers(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        url = f"{self.BASE_URL}/paper/search"
        params = {
            "query": query,
            "limit": limit,
            "fields": "paperId,title,authors,year,venue,citationCount,externalIds",
        }
        logger.info("Searching S2 for: %s", query)
        response = self._get_with_retry(url, params)
        if response is None or response.status_code != 200:
            return []
        return response.json().get("data", [])

    @staticmethod
    def load_sample_dataset(path: str | Path) -> dict[str, Any]:
        return json.loads(Path(path).read_text(encoding="utf-8"))
