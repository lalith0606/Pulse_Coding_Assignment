"""Playwright browser setup and utilities."""
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages Playwright browser instance and context."""
    
    def __init__(self, headless: bool = True):
        """Initialize browser manager.
        
        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def start(self):
        """Start Playwright and launch browser."""
        logger.info("Starting Playwright browser...")
        self.playwright = sync_playwright().start()
        
        # Launch Chromium browser
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        
        # Create browser context with realistic settings
        self.context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
            extra_http_headers={
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
            }
        )
        
        logger.info("Browser started successfully")
    
    def close(self):
        """Close browser and stop Playwright."""
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser closed")
    
    def new_page(self) -> Page:
        """Create a new page in the browser context.
        
        Returns:
            New page instance
        """
        if not self.context:
            raise RuntimeError("Browser context not initialized. Call start() first.")
        return self.context.new_page()
    
    def navigate_with_retry(self, page: Page, url: str, max_retries: int = 3, timeout: int = 30000) -> bool:
        """Navigate to URL with retry logic and error handling.
        
        Args:
            page: Page instance
            url: URL to navigate to
            max_retries: Maximum number of retry attempts
            timeout: Navigation timeout in milliseconds
            
        Returns:
            True if navigation successful, False otherwise
        """
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Navigating to {url} (attempt {attempt}/{max_retries})")
                
                response = page.goto(
                    url,
                    wait_until='networkidle',
                    timeout=timeout
                )
                
                if response and response.status == 403:
                    logger.warning(f"HTTP 403 Forbidden for {url} - Possible blocking detected. Scraping skipped due to platform restrictions.")
                    return False
                
                if response and response.status >= 400:
                    logger.warning(f"HTTP {response.status} for {url} - Access denied. Scraping skipped or limited due to platform restrictions.")
                    if attempt < max_retries:
                        continue
                    return False
                
                # Wait a bit for JavaScript to render
                page.wait_for_timeout(3000)
                
                # Check for common blocking indicators
                content = page.content()
                if any(indicator in content.lower() for indicator in ['cloudflare', 'checking your browser', 'access denied', 'blocked']):
                    logger.warning(f"Possible blocking detected on {url} - Challenge page or access restriction encountered")
                    if attempt < max_retries:
                        logger.info(f"Retrying in 5 seconds...")
                        page.wait_for_timeout(5000)
                        continue
                    logger.info("Returning empty dataset gracefully")
                    return False
                
                logger.info(f"Successfully navigated to {url}")
                return True
                
            except Exception as e:
                logger.warning(f"Navigation attempt {attempt} failed: {str(e)}")
                if attempt < max_retries:
                    page.wait_for_timeout(5000)
                    continue
                return False
        
        return False

