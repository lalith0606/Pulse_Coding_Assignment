"""G2.com review scraper."""
from playwright.sync_api import Page
from typing import List, Dict, Optional
from datetime import datetime
import logging

from utils.browser import BrowserManager
from utils.date_utils import parse_date, format_date, is_date_in_range

logger = logging.getLogger(__name__)


# Static product registry mapping company names to G2 product review URLs
# This avoids blocked search pages and navigates directly to product pages
# Note: Selectors may evolve as G2 updates their HTML structure
G2_PRODUCT_REGISTRY = {
    "slack": "https://www.g2.com/products/slack/reviews",
    "zoom": "https://www.g2.com/products/zoom/reviews",
    "microsoft teams": "https://www.g2.com/products/microsoft-teams/reviews",
    "microsoft-teams": "https://www.g2.com/products/microsoft-teams/reviews",
    "notion": "https://www.g2.com/products/notion/reviews",
    "asana": "https://www.g2.com/products/asana/reviews",
    "trello": "https://www.g2.com/products/trello/reviews",
    "jira": "https://www.g2.com/products/jira/reviews",
    "confluence": "https://www.g2.com/products/confluence/reviews",
    "salesforce": "https://www.g2.com/products/salesforce/reviews",
    "hubspot": "https://www.g2.com/products/hubspot/reviews",
    "mailchimp": "https://www.g2.com/products/mailchimp/reviews",
    "stripe": "https://www.g2.com/products/stripe/reviews",
    "shopify": "https://www.g2.com/products/shopify/reviews",
    "wordpress": "https://www.g2.com/products/wordpress/reviews",
    "github": "https://www.g2.com/products/github/reviews",
    "gitlab": "https://www.g2.com/products/gitlab/reviews",
    "docker": "https://www.g2.com/products/docker/reviews",
    "aws": "https://www.g2.com/products/amazon-web-services-aws/reviews",
    "amazon web services": "https://www.g2.com/products/amazon-web-services-aws/reviews",
    "google cloud": "https://www.g2.com/products/google-cloud-platform/reviews",
    "azure": "https://www.g2.com/products/microsoft-azure/reviews",
    "microsoft azure": "https://www.g2.com/products/microsoft-azure/reviews",
}


class G2Scraper:
    """Scraper for G2.com product reviews."""
    
    def __init__(self, browser_manager: BrowserManager):
        """Initialize G2 scraper.
        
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
        if company_lower in G2_PRODUCT_REGISTRY:
            return G2_PRODUCT_REGISTRY[company_lower]
        
        # Try with common variations
        variations = [
            company_lower.replace(" ", "-"),
            company_lower.replace("-", " "),
            company_lower.replace(" ", ""),
        ]
        
        for variation in variations:
            if variation in G2_PRODUCT_REGISTRY:
                return G2_PRODUCT_REGISTRY[variation]
        
        return None
    
    def scrape(
        self,
        company: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        """Scrape reviews from G2.
        
        Args:
            company: Company name
            start_date: Start date for filtering reviews
            end_date: End date for filtering reviews
            
        Returns:
            List of review dictionaries
        """
        logger.info(f"Starting G2 scrape for {company}")
        reviews = []
        
        # Get product URL from registry
        product_url = self._get_product_url(company)
        if not product_url:
            logger.warning(f"Product '{company}' not found in G2 registry. Available products: {list(G2_PRODUCT_REGISTRY.keys())}")
            return reviews
        
        logger.info(f"Navigating directly to G2 product reviews: {product_url}")
        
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
            
            # Optional: Take screenshot for debugging
            # page.screenshot(path=f"g2_reviews_{company.replace(' ', '_')}.png", full_page=True)
            
            # Wait for review containers to appear
            # G2 uses various selectors - these may need updates if structure changes
            review_found = False
            review_selectors = [
                'article[data-testid="review"]',
                '[data-testid="review"]',
                '[class*="review-card"]',
                '[class*="ReviewCard"]',
                '.review',
                '[class*="review"]',
                'div[data-testid="review"]',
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
                    # G2 pagination selectors may change - update if needed
                    next_button = None
                    next_selectors = [
                        'a[aria-label="Next page"]',
                        'button[aria-label="Next page"]',
                        'a:has-text("Next")',
                        'button:has-text("Next")',
                        '.pagination a:has-text("Next")',
                        '.pagination button:has-text("Next")',
                        '[class*="pagination"] a[aria-label*="Next"]',
                        '[class*="pagination"] button[aria-label*="Next"]',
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
            
            logger.info(f"Scraped {len(reviews)} reviews from G2")
            
        except Exception as e:
            logger.error(f"Error during G2 scraping: {e}", exc_info=True)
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
            # These selectors may need updates if G2 changes their HTML structure
            review_selectors = [
                'article[data-testid="review"]',
                '[data-testid="review"]',
                '[class*="review-card"]',
                '[class*="ReviewCard"]',
                '.review',
                '[class*="review"]',
                'div[data-testid="review"]',
                '[class*="ReviewItem"]'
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
            # G2 review title selectors - may need updates if structure changes
            title = ""
            title_selectors = [
                'h3',
                'h4',
                '[class*="title"]',
                '[data-testid="review-title"]',
                '[class*="Title"]',
                '[class*="heading"]'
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
                '[data-testid="review-body"]',
                'p',
                '[class*="text"]',
                '[class*="description"]'
            ]
            for selector in body_selectors:
                try:
                    body_elem = element.query_selector(selector)
                    if body_elem:
                        text = body_elem.inner_text().strip()
                        if text and len(text) > 10:  # Ensure it's actual content
                            review_text = text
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
                '[data-testid="rating"]',
                'svg[class*="star"]',
                '[aria-label*="star"]',
                '[aria-label*="rating"]'
            ]
            for selector in rating_selectors:
                try:
                    rating_elem = element.query_selector(selector)
                    if rating_elem:
                        # Try to extract numeric rating
                        rating_text = (
                            rating_elem.get_attribute('aria-label') or
                            rating_elem.get_attribute('title') or
                            rating_elem.inner_text()
                        )
                        if rating_text:
                            import re
                            # Look for patterns like "4.5 out of 5" or "4.5 stars"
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
            
            # Extract reviewer name
            reviewer = ""
            reviewer_selectors = [
                '[class*="reviewer"]',
                '[class*="Reviewer"]',
                '[class*="author"]',
                '[class*="Author"]',
                '[data-testid="reviewer"]',
                '[class*="user"]',
                '[class*="User"]',
                'strong',
                'b',
                '[class*="name"]'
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
                '[data-testid="review-date"]',
                '[datetime]',
                '[class*="published"]'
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
                "source": "g2",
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
