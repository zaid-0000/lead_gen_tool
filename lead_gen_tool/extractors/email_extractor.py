"""
Email Extractor
Extracts and validates email addresses from web pages.
"""

import re
import logging
from typing import Set, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger("EmailExtractor")

# Comprehensive email regex pattern
EMAIL_REGEX = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
)

# Emails to exclude (likely invalid/spam traps)
EXCLUDED_PATTERNS = [
    r'example\.com$',
    r'test\.com$',
    r'domain\.com$',
    r'yoursite\.com$',
    r'email\.com$',
    r'placeholder',
    r'noreply',
    r'no-reply',
    r'donotreply',
    r'@\d+\.\d+',   # IP-based emails
    r'\.png$',
    r'\.jpg$',
    r'\.gif$',
    r'wixpress',
    r'sentry\.io',
    r'google\.com',
    r'facebook\.com',
    r'twitter\.com',
]


class EmailExtractor:
    """
    Extracts valid email addresses from a page using:
    1. HTML link extraction (mailto:)
    2. Regex on page text content
    3. Regex on raw HTML (for obfuscated emails)
    4. BeautifulSoup for structured parsing
    """

    def __init__(self):
        self._excluded = [re.compile(p, re.IGNORECASE) for p in EXCLUDED_PATTERNS]

    def extract_from_page(self, page) -> Set[str]:
        """
        Extract all valid email addresses from a Playwright page object.

        Args:
            page: Playwright page object

        Returns:
            Set of unique, validated email addresses
        """
        emails = set()

        try:
            # ── Method 1: mailto: links ──────────────────────────────────────
            mailto_emails = self._extract_mailto_links(page)
            emails.update(mailto_emails)

            # ── Method 2: Page text content ──────────────────────────────────
            try:
                text = page.inner_text("body")
                text_emails = self._extract_from_text(text)
                emails.update(text_emails)
            except Exception:
                pass

            # ── Method 3: Raw HTML (catches obfuscated/encoded emails) ────────
            try:
                html = page.content()
                html_emails = self._extract_from_html(html)
                emails.update(html_emails)
            except Exception:
                pass

            # Filter and validate
            emails = {e for e in emails if self._is_valid_email(e)}

        except Exception as e:
            logger.debug(f"Email extraction error: {e}")

        return emails

    def extract_from_text(self, text: str) -> Set[str]:
        """Extract emails from a raw text string."""
        emails = self._extract_from_text(text)
        return {e for e in emails if self._is_valid_email(e)}

    def _extract_mailto_links(self, page) -> Set[str]:
        """Find all mailto: links on the page."""
        emails = set()
        try:
            links = page.query_selector_all('a[href^="mailto:"]')
            for link in links:
                href = link.get_attribute("href") or ""
                email = href.replace("mailto:", "").split("?")[0].strip()
                if email:
                    emails.add(email.lower())
        except Exception:
            pass
        return emails

    def _extract_from_text(self, text: str) -> Set[str]:
        """Extract emails using regex on text content."""
        if not text:
            return set()
        found = EMAIL_REGEX.findall(text)
        return {e.lower() for e in found}

    def _extract_from_html(self, html: str) -> Set[str]:
        """
        Extract emails from raw HTML.
        Handles common obfuscation like [at] and (dot).
        """
        if not html:
            return set()

        # Decode common obfuscation
        decoded = html
        decoded = re.sub(r'\[at\]|\(at\)', '@', decoded, flags=re.IGNORECASE)
        decoded = re.sub(r'\[dot\]|\(dot\)', '.', decoded, flags=re.IGNORECASE)
        decoded = re.sub(r'\s+at\s+', '@', decoded)

        # Remove HTML tags for cleaner matching
        try:
            soup = BeautifulSoup(decoded, "html.parser")
            text = soup.get_text(separator=" ")
        except Exception:
            text = re.sub(r'<[^>]+>', ' ', decoded)

        return self._extract_from_text(text)

    def _is_valid_email(self, email: str) -> bool:
        """
        Validate an email address:
        1. Must match email format
        2. Must not match exclusion patterns
        3. Must have valid TLD length
        4. Must not be too long
        """
        if not email or len(email) > 100:
            return False

        if not EMAIL_REGEX.match(email):
            return False

        # Check exclusion patterns
        for pattern in self._excluded:
            if pattern.search(email):
                return False

        # Must have at least one character before @
        local, _, domain = email.partition("@")
        if len(local) < 1 or len(domain) < 3:
            return False

        # TLD must be 2-10 chars
        tld = domain.rsplit(".", 1)[-1]
        if not (2 <= len(tld) <= 10):
            return False

        return True
