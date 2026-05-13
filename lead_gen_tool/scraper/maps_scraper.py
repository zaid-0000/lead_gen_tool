"""
Google Maps Scraper
Playwright-based automation for extracting business leads from Google Maps.
"""

import time
import random
import logging
import re
from typing import Callable, Dict, List, Optional, Any
from pathlib import Path

logger = logging.getLogger("Scraper")


class GoogleMapsScraper:
    """
    Core scraper that automates Google Maps to extract business listings.

    Uses Playwright for browser automation with:
    - Smart scrolling to load all results
    - Data extraction from each listing
    - Website crawling for email & social links
    - CAPTCHA detection
    - Retry logic
    """

    MAPS_URL = "https://www.google.com/maps/search/{query}"
    MAX_RETRIES = 3
    SCROLL_PAUSE = 1.5

    def __init__(
        self,
        config: Dict[str, Any],
        on_lead: Callable[[Dict], None],
        on_log: Callable[[str, str], None],
        on_progress: Callable[[int, int, str], None],
        on_complete: Callable[[], None],
    ):
        self.config = config
        self.on_lead = on_lead
        self.on_log = on_log
        self.on_progress = on_progress
        self.on_complete = on_complete

        self._stop_flag = False
        self._seen_urls: set = set()
        self._seen_names: set = set()

        # Import sub-extractors
        from extractors.email_extractor import EmailExtractor
        from extractors.social_extractor import SocialExtractor

        self.email_extractor = EmailExtractor()
        self.social_extractor = SocialExtractor()

    def stop(self):
        """Signal the scraper to stop gracefully."""
        self._stop_flag = True
        self.on_log("Stop signal sent.", "WARNING")

    def scrape(self, query: str):
        """
        Main scraping entry point.
        Opens browser, searches query, extracts all listings.
        """
        try:
            from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

            self.on_log("🌐 Launching Chromium browser...", "INFO")

            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    headless=self.config.get("headless", False),
                    args=[
                        "--no-sandbox",
                        "--disable-blink-features=AutomationControlled",
                        "--disable-dev-shm-usage",
                        "--lang=en-US",
                    ]
                )

                context = browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    user_agent=(
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                    locale="en-US",
                )

                page = context.new_page()
                page.set_default_timeout(30_000)

                # ── Navigate to Google Maps ──────────────────────────────────
                encoded_query = query.replace(" ", "+")
                url = f"https://www.google.com/maps/search/{encoded_query}"
                self.on_log(f"🔍 Navigating to: {url}", "INFO")
                page.goto(url, wait_until="domcontentloaded")
                self._random_delay(2, 3)

                # Dismiss cookies if present
                self._dismiss_cookies(page)

                # ── Wait for results panel ───────────────────────────────────
                self.on_log("⏳ Waiting for search results...", "INFO")
                try:
                    page.wait_for_selector('div[role="feed"]', timeout=15_000)
                except PWTimeout:
                    self.on_log("❌ No results panel found. Try a different query.", "ERROR")
                    return

                # ── Check for CAPTCHA ────────────────────────────────────────
                if self._detect_captcha(page):
                    self.on_log("⚠️ CAPTCHA detected! Please solve it manually.", "WARNING")
                    self._random_delay(15, 30)  # Give user time

                # ── Scroll to load all listings ──────────────────────────────
                self.on_log("📜 Scrolling to load all results...", "INFO")
                listing_urls = self._scroll_and_collect_listings(page)

                max_r = self.config.get("max_results", 100)
                listing_urls = listing_urls[:max_r]
                total = len(listing_urls)
                self.on_log(f"✅ Found {total} listings. Starting extraction...", "SUCCESS")

                # ── Extract each listing ─────────────────────────────────────
                for idx, listing_url in enumerate(listing_urls):
                    if self._stop_flag:
                        self.on_log("⏹ Scraping stopped by user.", "WARNING")
                        break

                    self.on_progress(idx + 1, total, f"Scraping listing {idx+1}")
                    self.on_log(f"📍 [{idx+1}/{total}] Extracting business data...", "INFO")

                    lead = self._extract_listing(page, listing_url, context)
                    if lead:
                        self._post_process_lead(lead)
                        if self._is_duplicate(lead):
                            self.on_log(f"  ↩ Duplicate skipped: {lead.get('name','')}", "WARNING")
                            continue
                        self.on_lead(lead)
                        self.on_log(
                            f"  ✔ {lead.get('name','?')} | {lead.get('phone','—')} | {lead.get('email','—')}",
                            "DATA"
                        )

                    self._random_delay(
                        self.config.get("delay", 2) * 0.8,
                        self.config.get("delay", 2) * 1.4
                    )

                browser.close()

        except ImportError:
            self.on_log(
                "❌ Playwright not installed. Run: pip install playwright && playwright install chromium",
                "ERROR"
            )
        except Exception as e:
            self.on_log(f"❌ Fatal scraper error: {e}", "ERROR")
            logger.error(f"Scraper error: {e}", exc_info=True)
        finally:
            self.on_complete()

    def _dismiss_cookies(self, page):
        """Try to dismiss Google cookie consent dialog."""
        try:
            for selector in ['button[aria-label="Accept all"]', 'button[aria-label="Reject all"]',
                              'button:has-text("Accept all")', 'button:has-text("I agree")']:
                btn = page.query_selector(selector)
                if btn:
                    btn.click()
                    self._random_delay(0.5, 1)
                    break
        except Exception:
            pass

    def _detect_captcha(self, page) -> bool:
        """Check if a CAPTCHA is present on the page."""
        try:
            content = page.content().lower()
            return any(term in content for term in ["captcha", "unusual traffic", "are you a robot"])
        except Exception:
            return False

    def _scroll_and_collect_listings(self, page) -> List[str]:
        """
        Scroll the results panel to load all listings,
        then collect their URLs.
        """
        urls = []
        max_results = self.config.get("max_results", 100)
        feed_selector = 'div[role="feed"]'
        prev_count = 0
        no_change_count = 0

        for attempt in range(60):  # max 60 scroll attempts
            if self._stop_flag:
                break

            # Collect current listings
            items = page.query_selector_all('a[href*="/maps/place/"]')
            current_urls = list({
                item.get_attribute("href")
                for item in items
                if item.get_attribute("href")
            })
            urls = current_urls

            # Check if we have enough
            if len(urls) >= max_results:
                self.on_log(f"  📌 Reached max results limit ({max_results})", "INFO")
                break

            # Check if end of list reached
            end_text = page.query_selector('span:has-text("You\'ve reached the end")')
            if end_text:
                self.on_log("  📌 Reached end of results.", "INFO")
                break

            # Check for no progress
            if len(urls) == prev_count:
                no_change_count += 1
                if no_change_count >= 5:
                    self.on_log("  📌 No more results loading.", "INFO")
                    break
            else:
                no_change_count = 0
                prev_count = len(urls)
                self.on_log(f"  📜 Loaded {len(urls)} listings...", "INFO")

            # Scroll the feed
            try:
                feed = page.query_selector(feed_selector)
                if feed:
                    page.evaluate(
                        "el => el.scrollBy(0, 800)",
                        feed
                    )
                else:
                    page.keyboard.press("End")
            except Exception:
                pass

            self._random_delay(self.SCROLL_PAUSE, self.SCROLL_PAUSE + 1)

        return urls[:max_results]

    def _extract_listing(self, page, url: str, context) -> Optional[Dict]:
        """
        Navigate to a single business listing and extract all data fields.
        """
        lead = {}
        for attempt in range(self.MAX_RETRIES):
            try:
                page.goto(url, wait_until="domcontentloaded")
                self._random_delay(1.5, 2.5)

                # Wait for business name to load
                page.wait_for_selector('h1', timeout=10_000)

                # ── Basic Info ──────────────────────────────────────────────
                lead["name"] = self._safe_text(page, 'h1')
                lead["maps_url"] = page.url

                # ── Address ─────────────────────────────────────────────────
                lead["address"] = self._extract_address(page)

                # ── Phone ───────────────────────────────────────────────────
                lead["phone"] = self._extract_phone(page)

                # ── Website ─────────────────────────────────────────────────
                lead["website"] = self._extract_website(page)

                # ── Rating & Reviews ─────────────────────────────────────────
                rating_info = self._extract_rating(page)
                lead["rating"] = rating_info.get("rating", "")
                lead["reviews"] = rating_info.get("reviews", "")

                # ── Category ─────────────────────────────────────────────────
                lead["category"] = self._extract_category(page)

                # ── Hours ────────────────────────────────────────────────────
                lead["hours"] = self._extract_hours(page)

                # ── Email from website ────────────────────────────────────────
                if self.config.get("extract_email") and lead.get("website"):
                    lead["email"] = self._crawl_website_for_email(lead["website"], context)
                else:
                    lead["email"] = ""

                # ── Social Media from website ─────────────────────────────────
                if self.config.get("extract_social") and lead.get("website"):
                    social = self._crawl_website_for_social(lead["website"], context)
                    lead["facebook"] = social.get("facebook", "")
                    lead["instagram"] = social.get("instagram", "")
                    lead["linkedin"] = social.get("linkedin", "")
                else:
                    lead["facebook"] = ""
                    lead["instagram"] = ""
                    lead["linkedin"] = ""

                return lead

            except Exception as e:
                self.on_log(f"  ⚠ Retry {attempt+1}/{self.MAX_RETRIES}: {e}", "WARNING")
                self._random_delay(2, 4)

        return None

    def _extract_address(self, page) -> str:
        """Extract full business address from Maps listing."""
        selectors = [
            'button[data-item-id="address"]',
            '[aria-label*="Address"]',
            'button[data-tooltip="Copy address"]',
        ]
        for sel in selectors:
            try:
                el = page.query_selector(sel)
                if el:
                    text = el.inner_text().strip()
                    if text:
                        return text
            except Exception:
                pass

        # Fallback: look for address in page text patterns
        try:
            content = page.content()
            # Find address from structured data
            match = re.search(r'"address":\s*"([^"]{10,100})"', content)
            if match:
                return match.group(1)
        except Exception:
            pass
        return ""

    def _extract_phone(self, page) -> str:
        """Extract phone number from Maps listing."""
        selectors = [
            'button[data-item-id*="phone"]',
            '[aria-label*="Phone"]',
            'button[data-tooltip="Copy phone number"]',
        ]
        for sel in selectors:
            try:
                el = page.query_selector(sel)
                if el:
                    text = el.inner_text().strip()
                    if text:
                        return text
            except Exception:
                pass

        # Regex fallback from page content
        try:
            text = page.inner_text("body")
            patterns = [
                r'\+?[\d\s\-\(\)]{10,20}',
                r'\+\d{1,3}[\s\-]?\d{5,15}',
            ]
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    candidate = match.group().strip()
                    if len(re.sub(r'\D', '', candidate)) >= 8:
                        return candidate
        except Exception:
            pass
        return ""

    def _extract_website(self, page) -> str:
        """Extract business website URL."""
        selectors = [
            'a[data-item-id="authority"]',
            '[aria-label*="Website"]',
            'a[href^="http"]:not([href*="google"])',
        ]
        for sel in selectors:
            try:
                el = page.query_selector(sel)
                if el:
                    href = el.get_attribute("href") or ""
                    if href and "google" not in href and href.startswith("http"):
                        return href
            except Exception:
                pass
        return ""

    def _extract_rating(self, page) -> Dict:
        """Extract star rating and review count."""
        result = {}
        try:
            # Rating
            rating_el = page.query_selector('span[aria-hidden="true"]')
            if rating_el:
                rating_text = rating_el.inner_text().strip()
                if re.match(r'^\d\.\d$', rating_text):
                    result["rating"] = rating_text

            # Try structured approach with multiple selectors
            for sel in ['div[jsaction*="pane.rating"]', 'button[jsaction*="reviewChart"]']:
                el = page.query_selector(sel)
                if el:
                    text = el.inner_text()
                    r_match = re.search(r'(\d\.\d)', text)
                    rev_match = re.search(r'([\d,]+)\s*review', text, re.IGNORECASE)
                    if r_match:
                        result["rating"] = r_match.group(1)
                    if rev_match:
                        result["reviews"] = rev_match.group(1).replace(",", "")
                    break
        except Exception:
            pass
        return result

    def _extract_category(self, page) -> str:
        """Extract business category/type."""
        try:
            # Category is usually below the business name
            els = page.query_selector_all('button[jsaction*="category"]')
            for el in els:
                text = el.inner_text().strip()
                if text and len(text) < 50:
                    return text

            # Fallback: look for category pattern in page
            text = page.inner_text("body")
            match = re.search(r'·\s*([A-Za-z\s&]{3,40})\s*·', text)
            if match:
                return match.group(1).strip()
        except Exception:
            pass
        return ""

    def _extract_hours(self, page) -> str:
        """Extract opening hours."""
        try:
            # Try clicking the hours section to expand it
            hours_btn = page.query_selector('[aria-label*="hours"]')
            if hours_btn:
                hours_btn.click()
                self._random_delay(0.5, 1)

            for sel in ['table[class*="hours"]', 'div[aria-label*="Hours"]']:
                el = page.query_selector(sel)
                if el:
                    return el.inner_text().strip()[:200]
        except Exception:
            pass
        return ""

    def _crawl_website_for_email(self, website_url: str, context) -> str:
        """
        Visit the business website and crawl for email addresses.
        Checks homepage, contact page, about page, and footer.
        """
        emails = set()
        pages_to_check = [website_url]

        try:
            page = context.new_page()
            page.set_default_timeout(15_000)

            try:
                page.goto(website_url, wait_until="domcontentloaded")
                self._random_delay(1, 2)

                # Extract from homepage
                homepage_emails = self.email_extractor.extract_from_page(page)
                emails.update(homepage_emails)

                # Find and visit contact/about pages
                if not emails:
                    sub_links = self._find_contact_links(page, website_url)
                    for link in sub_links[:3]:
                        if self._stop_flag:
                            break
                        try:
                            page.goto(link, wait_until="domcontentloaded")
                            self._random_delay(0.8, 1.5)
                            sub_emails = self.email_extractor.extract_from_page(page)
                            emails.update(sub_emails)
                            if emails:
                                break
                        except Exception:
                            continue

            except Exception as e:
                logger.debug(f"Website crawl error for {website_url}: {e}")
            finally:
                page.close()

        except Exception as e:
            logger.debug(f"Could not open website: {e}")

        # Return best email (prefer info@, contact@, etc.)
        if emails:
            priority = [e for e in emails if any(p in e.lower() for p in ["info", "contact", "hello", "support", "sales"])]
            return priority[0] if priority else list(emails)[0]
        return ""

    def _crawl_website_for_social(self, website_url: str, context) -> Dict:
        """Visit business website and extract social media links."""
        try:
            page = context.new_page()
            page.set_default_timeout(15_000)
            try:
                page.goto(website_url, wait_until="domcontentloaded")
                self._random_delay(0.5, 1)
                result = self.social_extractor.extract_from_page(page)
                return result
            finally:
                page.close()
        except Exception:
            return {}

    def _find_contact_links(self, page, base_url: str) -> List[str]:
        """Find contact, about, privacy links on a page."""
        keywords = ["contact", "about", "reach", "connect", "get-in-touch", "support"]
        links = []
        try:
            anchors = page.query_selector_all("a[href]")
            for a in anchors:
                href = a.get_attribute("href") or ""
                text = (a.inner_text() or "").lower()
                if any(kw in href.lower() or kw in text for kw in keywords):
                    # Make absolute
                    if href.startswith("/"):
                        from urllib.parse import urlparse
                        parsed = urlparse(base_url)
                        href = f"{parsed.scheme}://{parsed.netloc}{href}"
                    elif href.startswith("http"):
                        pass
                    else:
                        continue
                    if href not in links:
                        links.append(href)
        except Exception:
            pass
        return links

    def _post_process_lead(self, lead: Dict):
        """Clean and normalize lead data."""
        # Clean phone number
        if lead.get("phone"):
            lead["phone"] = re.sub(r'[^\d\+\-\s\(\)]', '', lead["phone"]).strip()

        # Ensure website has protocol
        if lead.get("website") and not lead["website"].startswith("http"):
            lead["website"] = "https://" + lead["website"]

        # Trim whitespace from all string fields
        for key, val in lead.items():
            if isinstance(val, str):
                lead[key] = val.strip()

    def _is_duplicate(self, lead: Dict) -> bool:
        """Check if this lead is a duplicate."""
        if not self.config.get("remove_duplicates", True):
            return False

        name = lead.get("name", "").lower()
        phone = lead.get("phone", "")
        maps_url = lead.get("maps_url", "")

        # Check by URL
        if maps_url and maps_url in self._seen_urls:
            return True
        if maps_url:
            self._seen_urls.add(maps_url)

        # Check by name+phone
        key = f"{name}|{phone}"
        if key in self._seen_names:
            return True
        self._seen_names.add(key)

        return False

    def _safe_text(self, page, selector: str, default: str = "") -> str:
        """Safely extract text from a selector."""
        try:
            el = page.query_selector(selector)
            return el.inner_text().strip() if el else default
        except Exception:
            return default

    def _random_delay(self, min_sec: float = 1.0, max_sec: float = 2.5):
        """Add a random delay to simulate human behavior."""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)
