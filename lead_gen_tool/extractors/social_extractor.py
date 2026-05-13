"""
Social Media Extractor
Detects and extracts social media profile URLs from web pages.
"""

import re
import logging
from typing import Dict, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger("SocialExtractor")

# Social media URL patterns
SOCIAL_PATTERNS = {
    "facebook": [
        re.compile(r'https?://(?:www\.)?facebook\.com/(?!sharer|share|dialog|login|plugins)([A-Za-z0-9_.%-]+/?)', re.IGNORECASE),
        re.compile(r'https?://(?:www\.)?fb\.com/([A-Za-z0-9_.%-]+/?)', re.IGNORECASE),
    ],
    "instagram": [
        re.compile(r'https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.]+/?)', re.IGNORECASE),
    ],
    "linkedin": [
        re.compile(r'https?://(?:www\.)?linkedin\.com/(?:company|in|school)/([A-Za-z0-9_\-%.]+/?)', re.IGNORECASE),
    ],
    "twitter": [
        re.compile(r'https?://(?:www\.)?(?:twitter|x)\.com/([A-Za-z0-9_]+/?)', re.IGNORECASE),
    ],
    "youtube": [
        re.compile(r'https?://(?:www\.)?youtube\.com/(?:channel|c|user)/([A-Za-z0-9_\-]+/?)', re.IGNORECASE),
        re.compile(r'https?://(?:www\.)?youtube\.com/@([A-Za-z0-9_\-]+/?)', re.IGNORECASE),
    ],
}

# False positive patterns to exclude
FACEBOOK_EXCLUDES = [
    "facebook.com/sharer",
    "facebook.com/share",
    "facebook.com/dialog",
    "facebook.com/login",
    "facebook.com/plugins",
    "facebook.com/tr",
    "facebook.com/v",
    "facebook.com/photo",
    "connect.facebook",
]

INSTAGRAM_EXCLUDES = [
    "instagram.com/p/",
    "instagram.com/reel/",
    "instagram.com/tv/",
    "instagram.com/stories/",
]


class SocialExtractor:
    """
    Extracts social media profile URLs from web pages.
    
    Searches:
    1. All hyperlinks on the page
    2. Raw HTML for social media URL patterns
    3. Common social link containers (footer, header, social-icons divs)
    """

    def extract_from_page(self, page) -> Dict[str, str]:
        """
        Extract social media URLs from a Playwright page.
        
        Returns:
            Dict with keys: facebook, instagram, linkedin, twitter, youtube
        """
        results = {}

        try:
            # Get all href links
            links = self._get_all_links(page)

            # Also get raw HTML for pattern matching
            html = page.content()

            # Match against each platform
            for platform, patterns in SOCIAL_PATTERNS.items():
                url = self._find_social_url(links, html, platform, patterns)
                if url:
                    results[platform] = url

        except Exception as e:
            logger.debug(f"Social extraction error: {e}")

        return results

    def extract_from_html(self, html: str) -> Dict[str, str]:
        """Extract social media URLs from raw HTML string."""
        results = {}
        try:
            soup = BeautifulSoup(html, "html.parser")
            links = [a.get("href", "") for a in soup.find_all("a", href=True)]

            for platform, patterns in SOCIAL_PATTERNS.items():
                url = self._find_social_url(links, html, platform, patterns)
                if url:
                    results[platform] = url
        except Exception as e:
            logger.debug(f"HTML social extraction error: {e}")
        return results

    def _get_all_links(self, page) -> list:
        """Get all href attributes from the page."""
        try:
            links = page.eval_on_selector_all(
                "a[href]",
                "els => els.map(e => e.href || e.getAttribute('href')).filter(Boolean)"
            )
            return links or []
        except Exception:
            return []

    def _find_social_url(
        self,
        links: list,
        html: str,
        platform: str,
        patterns: list
    ) -> Optional[str]:
        """
        Find the best social media URL for a platform from links and HTML.
        
        Prioritizes links (user-placed) over HTML raw matches.
        """
        candidates = []

        # ── From actual <a href> links ────────────────────────────────────────
        for link in links:
            if not link:
                continue
            for pattern in patterns:
                if pattern.search(link):
                    cleaned = self._clean_url(link, platform)
                    if cleaned and self._is_valid_social_url(cleaned, platform):
                        candidates.append(cleaned)
                        break

        # ── From raw HTML (for lazy-loaded or JS-rendered links) ─────────────
        if not candidates:
            for pattern in patterns:
                for match in pattern.finditer(html):
                    url = match.group(0)
                    cleaned = self._clean_url(url, platform)
                    if cleaned and self._is_valid_social_url(cleaned, platform):
                        candidates.append(cleaned)

        if candidates:
            # Prefer shorter (profile) URLs over long post URLs
            candidates.sort(key=len)
            return candidates[0]

        return None

    def _clean_url(self, url: str, platform: str) -> str:
        """Clean and normalize a social media URL."""
        # Remove trailing slashes and query params
        url = url.rstrip("/").split("?")[0].split("#")[0]

        # Ensure https
        if url.startswith("//"):
            url = "https:" + url
        elif not url.startswith("http"):
            url = "https://" + url

        return url

    def _is_valid_social_url(self, url: str, platform: str) -> bool:
        """Validate that a URL is a real profile link."""
        url_lower = url.lower()

        if platform == "facebook":
            for excl in FACEBOOK_EXCLUDES:
                if excl in url_lower:
                    return False
            # Must have some path after facebook.com/
            parts = url.split("facebook.com/")
            if len(parts) < 2 or not parts[1]:
                return False

        elif platform == "instagram":
            for excl in INSTAGRAM_EXCLUDES:
                if excl in url_lower:
                    return False
            parts = url.split("instagram.com/")
            if len(parts) < 2 or not parts[1]:
                return False

        elif platform == "linkedin":
            if "linkedin.com/company/" not in url_lower and \
               "linkedin.com/in/" not in url_lower and \
               "linkedin.com/school/" not in url_lower:
                return False

        return True
