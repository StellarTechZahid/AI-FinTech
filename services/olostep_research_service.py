"""Evidence-focused web research through the Olostep Search API."""

import os
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv


class OlostepResearchService:
    """Olostep web-research integration service.

    OOP: this service encapsulates external research requests and source
    normalization behind a consistent search_company() method.
    """

    ENDPOINT = "https://api.olostep.com/v1/searches"
    MAX_LINKS_PER_QUERY = 5
    MAX_CONTENT_CHARS = 6500
    MAX_TOTAL_CONTENT_CHARS = 24000

    # CONSTRUCTOR: stores the configuration needed by this service instance.
    def __init__(self):
        load_dotenv()
        self.api_key = os.getenv("OLOSTEP_API_KEY")
        self.enabled = bool(self.api_key) and os.getenv("OLOSTEP_ENABLED", "true").lower() in {
            "1", "true", "yes", "on"
        }
        self.timeout = int(os.getenv("OLOSTEP_TIMEOUT_SECONDS", "90"))

    def search_company(self, company_name, ticker, exchange=None, country=None):
        """Return source records with URLs and extracted page text, or an explicit disabled state."""
        if not self.enabled:
            return {
                "enabled": False,
                "status": "disabled",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "sources": [],
                "message": "Olostep is disabled or OLOSTEP_API_KEY is not configured.",
            }

        company = str(company_name or ticker).strip()
        listing_context = " ".join(str(value) for value in (ticker, exchange, country) if value)
        queries = [
            f'"{company}" {listing_context} official investor relations annual report financial statements latest results',
            f'"{company}" {listing_context} stock exchange filings material announcements regulatory disclosures',
            f'"{company}" {listing_context} industry competitors business outlook recent developments',
        ]
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        sources = []
        seen_urls = set()
        errors = []
        remaining_chars = self.MAX_TOTAL_CONTENT_CHARS

        for query in queries:
            try:
                response = requests.post(
                    self.ENDPOINT,
                    headers=headers,
                    json={
                        "query": query,
                        "limit": self.MAX_LINKS_PER_QUERY,
                        "scrape_options": {
                            "formats": ["markdown"],
                            "timeout": 25,
                        },
                    },
                    timeout=self.timeout,
                )
                response.raise_for_status()
                payload = response.json()
                links = (payload.get("result") or {}).get("links") or []
                for item in links:
                    url = item.get("url")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    content = item.get("markdown_content") or ""
                    content = content[:min(self.MAX_CONTENT_CHARS, remaining_chars)]
                    remaining_chars -= len(content)
                    metadata = item.get("page_metadata") or {}
                    sources.append({
                        "title": item.get("title") or metadata.get("title") or "Untitled source",
                        "url": url,
                        "description": item.get("description") or "",
                        "content_excerpt": content,
                        "source_type": self._classify_source(url),
                        "publication_date": metadata.get("published_date") or metadata.get("date_published"),
                        "retrieved_at": datetime.now(timezone.utc).isoformat(),
                        "search_query": query,
                        "search_id": payload.get("id"),
                    })
                    if remaining_chars <= 0:
                        break
                if remaining_chars <= 0:
                    break
            except requests.RequestException as exc:
                errors.append(f"{exc.__class__.__name__}")
            except (ValueError, TypeError, KeyError) as exc:
                errors.append(f"Response parsing: {exc.__class__.__name__}")

        status = "complete" if sources and not errors else (
            "partial" if sources else "unavailable"
        )
        return {
            "enabled": True,
            "status": status,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "sources": sources,
            "errors": errors,
            "message": (
                f"Collected {len(sources)} source record(s) through Olostep."
                if sources else "Olostep returned no usable source records."
            ),
        }

    @staticmethod
    def _classify_source(url):
        host = url.lower().split("//")[-1].split("/")[0].lower()
        official_markers = (
            ".gov", "sec.gov", "psx.com.pk", "londonstockexchange.com",
            "nasdaq.com", "nyse.com", "hkexnews.hk", "investor.",
            "investors.", "ir.", "bseindia.com", "nseindia.com",
        )
        return "official_or_exchange" if any(marker in host for marker in official_markers) else "third_party"
