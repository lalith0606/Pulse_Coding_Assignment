"""Capterra.com review scraper."""
from playwright.sync_api import Page
from typing import List, Dict, Optional
from datetime import datetime
import logging

from utils.browser import BrowserManager
from utils.date_utils import parse_date, format_date, is_date_in_range

logger = logging.getLogger(__name__)


# Static product registry mapping company names to Capterra product review URLs
# This avoids blocked search pages and navigates directly to product pages
# Note: Selectors may evolve as Capterra updates their HTML structure
CAPTERRA_PRODUCT_REGISTRY = {
    "slack": "https://www.capterra.com/p/136529/Slack/#reviews",
    "zoom": "https://www.capterra.com/p/166409/Zoom/#reviews",
    "microsoft teams": "https://www.capterra.com/p/145560/Microsoft-Teams/#reviews",
    "microsoft-teams": "https://www.capterra.com/p/145560/Microsoft-Teams/#reviews",
    "notion": "https://www.capterra.com/p/178820/Notion/#reviews",
    "asana": "https://www.capterra.com/p/145530/Asana/#reviews",
    "trello": "https://www.capterra.com/p/140243/Trello/#reviews",
    "jira": "https://www.capterra.com/p/144978/Jira/#reviews",
    "confluence": "https://www.capterra.com/p/144979/Confluence/#reviews",
    "salesforce": "https://www.capterra.com/p/145526/Salesforce/#reviews",
    "hubspot": "https://www.capterra.com/p/144978/HubSpot/#reviews",
    "mailchimp": "https://www.capterra.com/p/145527/Mailchimp/#reviews",
    "stripe": "https://www.capterra.com/p/144978/Stripe/#reviews",
    "shopify": "https://www.capterra.com/p/144978/Shopify/#reviews",
    "wordpress": "https://www.capterra.com/p/144978/WordPress/#reviews",
    "github": "https://www.capterra.com/p/144978/GitHub/#reviews",
    "gitlab": "https://www.capterra.com/p/144978/GitLab/#reviews",
    "docker": "https://www.capterra.com/p/144978/Docker/#reviews",
}


class CapterraScraper:
    """Scraper for Capterra.com product reviews."""
    
    def __init__(self, browser_manager: BrowserManager):
        """Initialize Capterra scraper.
        
        Args:
            browser_manager: BrowserManager instance
        """
        self.browser_manager = browser_manager
    
    def _get_product_url(self, company: str) -> Optional[str]:
        """Get product review URL from registry.
        
        Args:
            company: Company name
            
        Returns:
            Product review URL or None if not found
        """
        company_lower = company.lower().strip()
        
        # Direct lookup
        if company_lower in CAPTERRA_PRODUCT_REGISTRY:
            return CAPTERRA_PRODUCT_REGISTRY[company_lower]
        
        # Try with common variations
        variations = [
            company_lower.replace(" ", "-"),
            company_lower.replace("-", " "),
            company_lower.replace(" ", ""),
        ]
        
        for variation in variations:
            if variation in CAPTERRA_PRODUCT_REGISTRY:
                return CAPTERRA_PRODUCT_REGISTRY[variation]
        
        return None
    
    def scrape(
        self,
        company: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        """Scrape reviews from Capterra.
        
        Args:
            company: Company name
            start_date: Start date for filtering reviews
            end_date: End date for filtering reviews
            
        Returns:
            List of review dictionaries
        """
        logger.info(f"Starting Capterra scrape for {company}")
        reviews = []
        
        # Get product URL from registry
        product_url = self._get_product_url(company)
        if not product_url:
            logger.warning(f"Product '{company}' not found in Capterra registry. Available products: {list(CAPTERRA_PRODUCT_REGISTRY.keys())}")
            return reviews
        
        logger.info(f"Navigating directly to Capterra product reviews: {product_url}")
        
        page = self.browser_manager.new_page()
        
        try:
            # Navigate directly to product review page
            # Using domcontentloaded for faster initial load, then wait for JS
            response = page.goto(product_url, wait_until="domcontentloaded", timeout=30000)
            
            if response and response.status == 403:
                logger.warning(f"HTTP 403 Forbidden for {product_url} - Possible blocking detected. Scraping skipped due to platform restrictions.")
                logger.info("Returning empty dataset gracefully")
                return reviews
            
            if response and response.status >= 400:
                logger.warning(f"HTTP {response.status} for {product_url} - Access denied. Scraping skipped or limited due to platform restrictions.")
                logger.info("Returning empty dataset gracefully")
                return reviews
            
            # Wait for JavaScript to render content
            page.wait_for_timeout(4000)
            
            # Scroll to reviews section if using anchor (#reviews)
            if "#reviews" in product_url:
                try:
                    # Try to scroll to reviews section
                    page.evaluate("window.location.hash = 'reviews'")
                    page.wait_for_timeout(2000)
                except:
                    pass
            
            # Optional: Take screenshot for debugging
            # page.screenshot(path=f"capterra_reviews_{company.replace(' ', '_')}.png", full_page=True)
            
            # Wait for review cards to appear
            # Capterra uses various selectors - these may need updates if structure changes
            review_found = False
            review_selectors = [
                '.review-card',
                '[class*="review-card"]',
                '[class*="ReviewCard"]',
                '[class*="review"]',
                '[class*="Review"]',
                'article.review',
                '[id*="review"]',
                '[class*="ReviewItem"]'
            ]
            
            for selector in review_selectors:
                try:
                    page.wait_for_selector(selector, timeout=10000)
                    review_found = True
                    logger.debug(f"Found reviews using selector: {selector}")
                    break
                except:
                    continue
            
            if not review_found:
                logger.warning("No review containers found on page - Possible blocking detected or page structure changed")
                logger.info("Returning empty dataset gracefully")
                return reviews
            
            # Scrape all pages
            page_num = 1
            max_pages = 50  # Safety limit
            
            while page_num <= max_pages:
                logger.info(f"Scraping page {page_num}")
                
                # Extract reviews from current page
                page_reviews = self._extract_reviews_from_page(page, company, start_date, end_date)
                reviews.extend(page_reviews)
                
                # Handle pagination by clicking "Next" if present
                try:
                    # Look for pagination next button
                    # Capterra pagination selectors may change - update if needed
                    next_button = None
                    next_selectors = [
                        'a[aria-label="Next"]',
                        'button[aria-label="Next"]',
                        'a:has-text("Next")',
                        'button:has-text("Next")',
                        '.pagination-next',
                        '[class*="next"]',
                        '[class*="pagination"] a:has-text("Next")',
                        '[class*="pagination"] button:has-text("Next")',
                        'a[href*="page="]:has-text("Next")'
                    ]
                    
                    for selector in next_selectors:
                        try:
                            next_button = page.query_selector(selector)
                            if next_button:
                                break
                        except:
                            continue
                    
                    if next_button:
                        # Check if button is disabled
                        is_disabled = (
                            next_button.get_attribute('disabled') or
                            'disabled' in (next_button.get_attribute('class') or '') or
                            'inactive' in (next_button.get_attribute('class') or '').lower() or
                            next_button.get_attribute('aria-disabled') == 'true'
                        )
                        if is_disabled:
                            logger.info("Reached last page")
                            break
                        
                        # Click next button
                        next_button.click()
                        page.wait_for_timeout(3000)  # Wait for page to load
                        page_num += 1
                    else:
                        # No next button found, we're done
                        logger.info("No pagination found, stopping")
                        break
                except Exception as e:
                    logger.warning(f"Error checking for next page: {e}")
                    break
            
            logger.info(f"Scraped {len(reviews)} reviews from Capterra")
            
        except Exception as e:
            logger.error(f"Error during Capterra scraping: {e}", exc_info=True)
        finally:
            page.close()
        
        return reviews
    
    def _extract_reviews_from_page(
        self,
        page: Page,
        company: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        """Extract reviews from current page.
        
        Args:
            page: Playwright page instance
            company: Company name
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            List of review dictionaries
        """
        reviews = []
        
        try:
            # Try multiple selectors for review containers
            # These selectors may need updates if Capterra changes their HTML structure
            review_selectors = [
                '.review-card',
                '[class*="review-card"]',
                '[class*="ReviewCard"]',
                '.review',
                '[class*="review"]',
                '[class*="Review"]',
                'article.review',
                '.reviews-list > *',
                '.review-item',
                '[class*="ReviewItem"]',
                '[id*="review"]'
            ]
            
            review_elements = None
            for selector in review_selectors:
                try:
                    review_elements = page.query_selector_all(selector)
                    if review_elements and len(review_elements) > 0:
                        logger.debug(f"Found {len(review_elements)} reviews using selector: {selector}")
                        break
                except:
                    continue
            
            if not review_elements:
                logger.warning("No review elements found on page")
                return reviews
            
            for element in review_elements:
                try:
                    review = self._parse_review_element(element, company, start_date, end_date)
                    if review:
                        reviews.append(review)
                except Exception as e:
                    logger.warning(f"Error parsing review element: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error extracting reviews: {e}")
        
        return reviews
    
    def _parse_review_element(
        self,
        element,
        company: str,
        start_date: datetime,
        end_date: datetime
    ) -> Optional[Dict]:
        """Parse a single review element.
        
        Args:
            element: Playwright element handle
            company: Company name
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            Review dictionary or None if parsing fails or date out of range
        """
        try:
            # Extract title
            # Capterra review title selectors - may need updates if structure changes
            title = ""
            title_selectors = [
                'h3',
                'h4',
                '[class*="title"]',
                '[class*="Title"]',
                '[class*="heading"]',
                '[class*="Heading"]',
                'strong',
                'b'
            ]
            for selector in title_selectors:
                try:
                    title_elem = element.query_selector(selector)
                    if title_elem:
                        title = title_elem.inner_text().strip()
                        if title:
                            break
                except:
                    continue
            
            # Extract review body
            review_text = ""
            body_selectors = [
                '[class*="review-body"]',
                '[class*="ReviewBody"]',
                '[class*="content"]',
                '[class*="Content"]',
                '[class*="text"]',
                '[class*="Text"]',
                '[class*="description"]',
                'p',
                '.review-text',
                '[class*="reviewText"]'
            ]
            for selector in body_selectors:
                try:
                    body_elems = element.query_selector_all(selector)
                    for body_elem in body_elems:
                        text = body_elem.inner_text().strip()
                        if text and len(text) > 20:  # Likely the main review text
                            review_text = text
                            break
                    if review_text:
                        break
                except:
                    continue
            
            # Extract rating
            rating = None
            rating_selectors = [
                '[class*="rating"]',
                '[class*="Rating"]',
                '[class*="star"]',
                '[class*="Star"]',
                '[class*="score"]',
                '[class*="Score"]',
                'svg[class*="star"]',
                '[aria-label*="star"]',
                '[aria-label*="rating"]',
                '[data-rating]'
            ]
            for selector in rating_selectors:
                try:
                    rating_elem = element.query_selector(selector)
                    if rating_elem:
                        # Try data attribute first
                        data_rating = rating_elem.get_attribute('data-rating')
                        if data_rating:
                            try:
                                rating = float(data_rating)
                                break
                            except:
                                pass
                        
                        if not rating:
                            # Try to extract numeric rating from text
                            rating_text = (
                                rating_elem.get_attribute('aria-label') or
                                rating_elem.get_attribute('title') or
                                rating_elem.inner_text()
                            )
                            if rating_text:
                                import re
                                rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                                if rating_match:
                                    try:
                                        rating = float(rating_match.group(1))
                                        # Normalize to 5-point scale if needed
                                        if rating > 5:
                                            rating = rating / 2
                                        break
                                    except:
                                        pass
                except:
                    continue
            
            # Extract reviewer role/name
            reviewer = ""
            reviewer_selectors = [
                '[class*="reviewer"]',
                '[class*="Reviewer"]',
                '[class*="author"]',
                '[class*="Author"]',
                '[class*="user"]',
                '[class*="User"]',
                '[class*="name"]',
                '[class*="Name"]',
                '[class*="role"]',
                '[class*="Role"]',
                'strong',
                'b'
            ]
            for selector in reviewer_selectors:
                try:
                    reviewer_elem = element.query_selector(selector)
                    if reviewer_elem:
                        reviewer = reviewer_elem.inner_text().strip()
                        if reviewer and len(reviewer) < 100:  # Reasonable name length
                            break
                except:
                    continue
            
            # Extract date
            date_str = ""
            date_selectors = [
                '[class*="date"]',
                '[class*="Date"]',
                '[class*="time"]',
                '[class*="Time"]',
                'time',
                '[datetime]',
                '[class*="published"]',
                '[class*="Posted"]'
            ]
            for selector in date_selectors:
                try:
                    date_elem = element.query_selector(selector)
                    if date_elem:
                        date_str = (
                            date_elem.get_attribute('datetime') or
                            date_elem.get_attribute('title') or
                            date_elem.inner_text()
                        )
                        if date_str:
                            break
                except:
                    continue
            
            # Parse and filter by date
            if date_str:
                parsed_date = parse_date(date_str)
                if parsed_date:
                    if not is_date_in_range(date_str, start_date, end_date):
                        return None
                    date_str = format_date(parsed_date)
                else:
                    logger.debug(f"Could not parse date: {date_str}")
                    date_str = ""
            else:
                logger.debug("No date found for review")
                date_str = ""
            
            # Only return review if we have at least title or review text
            if not title and not review_text:
                return None
            
            return {
                "source": "capterra",
                "company": company,
                "title": title or "No title",
                "review": review_text or "",
                "rating": rating,
                "reviewer": reviewer or "",
                "date": date_str
            }
        
        except Exception as e:
            logger.warning(f"Error parsing review element: {e}")
            return None
