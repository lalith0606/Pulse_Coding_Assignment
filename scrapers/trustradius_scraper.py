"""TrustRadius.com review scraper."""
from playwright.sync_api import Page
from typing import List, Dict, Optional
from datetime import datetime
import logging

from utils.browser import BrowserManager
from utils.date_utils import parse_date, format_date, is_date_in_range

logger = logging.getLogger(__name__)


class TrustRadiusScraper:
    """Scraper for TrustRadius.com product reviews."""
    
    def __init__(self, browser_manager: BrowserManager):
        """Initialize TrustRadius scraper.
        
        Args:
            browser_manager: BrowserManager instance
        """
        self.browser_manager = browser_manager
    
    def scrape(
        self,
        company: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        """Scrape reviews from TrustRadius.
        
        Args:
            company: Company name
            start_date: Start date for filtering reviews
            end_date: End date for filtering reviews
            
        Returns:
            List of review dictionaries
        """
        logger.info(f"Starting TrustRadius scrape for {company}")
        reviews = []
        
        # Construct TrustRadius URL
        from utils.validators import slugify_company
        company_slug = slugify_company(company)
        base_url = f"https://www.trustradius.com/products/{company_slug}/reviews"
        
        page = self.browser_manager.new_page()
        
        try:
            # Navigate to reviews page
            if not self.browser_manager.navigate_with_retry(page, base_url):
                logger.error(f"Failed to navigate to TrustRadius reviews page for {company}")
                return reviews
            
            # Wait for reviews to load
            try:
                page.wait_for_selector('.review, [class*="review"], article.review, .review-item', timeout=10000)
            except Exception as e:
                logger.warning(f"Reviews selector not found: {e}")
                # Try alternative selectors
                try:
                    page.wait_for_selector('.reviews-container, .review-list', timeout=5000)
                except:
                    logger.warning("No reviews found on page")
                    return reviews
            
            # Scrape all pages
            page_num = 1
            max_pages = 50  # Safety limit
            
            while page_num <= max_pages:
                logger.info(f"Scraping page {page_num}")
                
                # Extract reviews from current page
                page_reviews = self._extract_reviews_from_page(page, company, start_date, end_date)
                reviews.extend(page_reviews)
                
                # Check for next page
                try:
                    # Look for pagination next button
                    next_button = page.query_selector(
                        'a[aria-label="Next"], '
                        'button[aria-label="Next"], '
                        'a:has-text("Next"), '
                        'button:has-text("Next"), '
                        '.pagination-next, '
                        '[class*="next"]'
                    )
                    
                    if next_button:
                        # Check if button is disabled
                        is_disabled = (
                            next_button.get_attribute('disabled') or
                            'disabled' in (next_button.get_attribute('class') or '') or
                            'inactive' in (next_button.get_attribute('class') or '').lower()
                        )
                        if is_disabled:
                            logger.info("Reached last page")
                            break
                        
                        # Click next button
                        next_button.click()
                        page.wait_for_timeout(3000)
                        page_num += 1
                    else:
                        # Try URL-based pagination
                        page_num += 1
                        next_url = f"{base_url}?page={page_num}"
                        if not self.browser_manager.navigate_with_retry(page, next_url):
                            logger.info("No more pages available")
                            break
                        
                        # Check if page has reviews
                        try:
                            page.wait_for_selector('.review, [class*="review"], article.review', timeout=5000)
                        except:
                            logger.info("No reviews on next page, stopping")
                            break
                except Exception as e:
                    logger.warning(f"Error checking for next page: {e}")
                    break
            
            logger.info(f"Scraped {len(reviews)} reviews from TrustRadius")
            
        except Exception as e:
            logger.error(f"Error during TrustRadius scraping: {e}", exc_info=True)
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
            review_selectors = [
                '.review',
                '[class*="review"]',
                'article.review',
                '.review-item',
                '.review-card',
                '[class*="review-card"]'
            ]
            
            review_elements = None
            for selector in review_selectors:
                review_elements = page.query_selector_all(selector)
                if review_elements:
                    logger.debug(f"Found {len(review_elements)} reviews using selector: {selector}")
                    break
            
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
            title = ""
            title_selectors = ['h3', 'h4', 'h2', '[class*="title"]', '[class*="heading"]', 'strong', 'b']
            for selector in title_selectors:
                title_elem = element.query_selector(selector)
                if title_elem:
                    title = title_elem.inner_text().strip()
                    if title:
                        break
            
            # Extract review body
            review_text = ""
            body_selectors = [
                '[class*="review-body"]',
                '[class*="content"]',
                '[class*="text"]',
                '[class*="description"]',
                'p',
                '.review-text'
            ]
            for selector in body_selectors:
                body_elems = element.query_selector_all(selector)
                for body_elem in body_elems:
                    text = body_elem.inner_text().strip()
                    if text and len(text) > 20:  # Likely the main review text
                        review_text = text
                        break
                if review_text:
                    break
            
            # Extract rating
            rating = None
            rating_selectors = [
                '[class*="rating"]',
                '[class*="star"]',
                '[class*="score"]',
                'svg[class*="star"]',
                '[aria-label*="star"]',
                '[data-rating]'
            ]
            for selector in rating_selectors:
                rating_elem = element.query_selector(selector)
                if rating_elem:
                    # Try data attribute first
                    data_rating = rating_elem.get_attribute('data-rating')
                    if data_rating:
                        try:
                            rating = float(data_rating)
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
                                except:
                                    pass
                    if rating:
                        break
            
            # Extract reviewer name
            reviewer = ""
            reviewer_selectors = [
                '[class*="reviewer"]',
                '[class*="author"]',
                '[class*="user"]',
                '[class*="name"]',
                '[class*="profile"]',
                'strong',
                'b'
            ]
            for selector in reviewer_selectors:
                reviewer_elem = element.query_selector(selector)
                if reviewer_elem:
                    reviewer = reviewer_elem.inner_text().strip()
                    if reviewer and len(reviewer) < 100:  # Reasonable name length
                        break
            
            # Extract date
            date_str = ""
            date_selectors = [
                '[class*="date"]',
                '[class*="time"]',
                'time',
                '[datetime]',
                '[class*="published"]'
            ]
            for selector in date_selectors:
                date_elem = element.query_selector(selector)
                if date_elem:
                    date_str = (
                        date_elem.get_attribute('datetime') or
                        date_elem.get_attribute('title') or
                        date_elem.inner_text()
                    )
                    if date_str:
                        break
            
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
                "source": "trustradius",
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

