"""Main CLI entry point for pulse-review-scraper."""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from utils.browser import BrowserManager
from utils.validators import validate_date_range, validate_source, slugify_company
from utils.logger import setup_logger
from scrapers.g2_scraper import G2Scraper
from scrapers.capterra_scraper import CapterraScraper
from scrapers.trustradius_scraper import TrustRadiusScraper

logger = setup_logger()


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description='Scrape SaaS product reviews from G2, Capterra, and TrustRadius',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --company "Slack" --source g2 --start-date 2024-01-01 --end-date 2024-12-31
  python main.py --company "Microsoft Teams" --source capterra --start-date 2024-06-01 --end-date 2024-06-30
  python main.py --company "Zoom" --source trustradius --start-date 2024-01-01 --end-date 2024-12-31
        """
    )
    
    parser.add_argument(
        '--company',
        type=str,
        required=True,
        help='Company/product name to scrape reviews for'
    )
    
    parser.add_argument(
        '--source',
        type=str,
        required=True,
        choices=['g2', 'capterra', 'trustradius'],
        help='Review source: g2, capterra, or trustradius'
    )
    
    parser.add_argument(
        '--start-date',
        type=str,
        required=True,
        help='Start date in YYYY-MM-DD format'
    )
    
    parser.add_argument(
        '--end-date',
        type=str,
        required=True,
        help='End date in YYYY-MM-DD format'
    )
    
    parser.add_argument(
        '--no-headless',
        action='store_false',
        dest='headless',
        default=True,
        help='Run browser in non-headless mode (show browser window). Default is headless mode.'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='.',
        help='Output directory for JSON files (default: current directory)'
    )
    
    args = parser.parse_args()
    
    # Validate inputs
    try:
        start_date, end_date = validate_date_range(args.start_date, args.end_date)
        source = validate_source(args.source)
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        sys.exit(1)
    
    company = args.company.strip()
    if not company:
        logger.error("Company name cannot be empty")
        sys.exit(1)
    
    logger.info(f"Starting scrape for {company} from {source}")
    logger.info(f"Date range: {args.start_date} to {args.end_date}")
    
    # Initialize browser manager
    browser_manager = BrowserManager(headless=args.headless)
    
    try:
        browser_manager.start()
        
        # Initialize appropriate scraper
        if source == 'g2':
            scraper = G2Scraper(browser_manager)
        elif source == 'capterra':
            scraper = CapterraScraper(browser_manager)
        elif source == 'trustradius':
            scraper = TrustRadiusScraper(browser_manager)
        else:
            logger.error(f"Unknown source: {source}")
            sys.exit(1)
        
        # Scrape reviews
        reviews = scraper.scrape(company, start_date, end_date)
        
        # Generate output filename
        company_slug = slugify_company(company)
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"output_{company_slug}_{source}.json"
        
        # Write output
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(reviews, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Scraped {len(reviews)} reviews")
        logger.info(f"Output written to: {output_file}")
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"Scraping Complete")
        print(f"{'='*60}")
        print(f"Company: {company}")
        print(f"Source: {source}")
        print(f"Date Range: {args.start_date} to {args.end_date}")
        print(f"Reviews Found: {len(reviews)}")
        print(f"Output File: {output_file}")
        print(f"{'='*60}\n")
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error during scraping: {e}", exc_info=True)
        sys.exit(1)
    finally:
        browser_manager.close()


if __name__ == '__main__':
    main()

