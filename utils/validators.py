"""Validation utilities for CLI arguments."""
from datetime import datetime
from typing import Tuple, Optional


SUPPORTED_SOURCES = ['g2', 'capterra', 'trustradius']


def validate_date_format(date_str: str) -> datetime:
    """Validate and parse date string in YYYY-MM-DD format.
    
    Args:
        date_str: Date string to validate
        
    Returns:
        Parsed datetime object
        
    Raises:
        ValueError: If date format is invalid
    """
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        raise ValueError(f"Invalid date format: {date_str}. Expected YYYY-MM-DD")


def validate_date_range(start_date: str, end_date: str) -> Tuple[datetime, datetime]:
    """Validate date range.
    
    Args:
        start_date: Start date string (YYYY-MM-DD)
        end_date: End date string (YYYY-MM-DD)
        
    Returns:
        Tuple of (start_datetime, end_datetime)
        
    Raises:
        ValueError: If dates are invalid or start_date > end_date
    """
    start = validate_date_format(start_date)
    end = validate_date_format(end_date)
    
    if start > end:
        raise ValueError(f"start_date ({start_date}) must be <= end_date ({end_date})")
    
    return start, end


def validate_source(source: str) -> str:
    """Validate source name.
    
    Args:
        source: Source name to validate
        
    Returns:
        Lowercased source name
        
    Raises:
        ValueError: If source is not supported
    """
    source_lower = source.lower()
    if source_lower not in SUPPORTED_SOURCES:
        raise ValueError(
            f"Unsupported source: {source}. "
            f"Supported sources: {', '.join(SUPPORTED_SOURCES)}"
        )
    return source_lower


def slugify_company(company: str) -> str:
    """Convert company name to URL-friendly slug.
    
    Args:
        company: Company name
        
    Returns:
        Slugified company name
    """
    import re
    # Convert to lowercase and replace spaces/special chars with hyphens
    slug = company.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)  # Remove special characters
    slug = re.sub(r'[-\s]+', '-', slug)   # Replace spaces with hyphens
    slug = slug.strip('-')                # Remove leading/trailing hyphens
    return slug

