"""Date utility functions for parsing and formatting dates."""
from datetime import datetime
from typing import Optional
import re


def parse_date(date_str: str) -> Optional[datetime]:
    """Parse various date formats to datetime object.
    
    Args:
        date_str: Date string in various formats
        
    Returns:
        datetime object or None if parsing fails
    """
    if not date_str:
        return None
    
    # Common date formats
    formats = [
        '%Y-%m-%d',
        '%m/%d/%Y',
        '%d/%m/%Y',
        '%B %d, %Y',
        '%b %d, %Y',
        '%d %B %Y',
        '%d %b %Y',
        '%Y-%m-%d %H:%M:%S',
    ]
    
    # Try each format
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    
    # Try relative dates like "2 months ago", "3 days ago"
    relative_pattern = r'(\d+)\s+(day|days|week|weeks|month|months|year|years)\s+ago'
    match = re.search(relative_pattern, date_str.lower())
    if match:
        from datetime import timedelta
        value = int(match.group(1))
        unit = match.group(2)
        
        now = datetime.now()
        if 'day' in unit:
            return now - timedelta(days=value)
        elif 'week' in unit:
            return now - timedelta(weeks=value)
        elif 'month' in unit:
            return now - timedelta(days=value * 30)
        elif 'year' in unit:
            return now - timedelta(days=value * 365)
    
    return None


def format_date(date_obj: datetime) -> str:
    """Format datetime object to YYYY-MM-DD string.
    
    Args:
        date_obj: datetime object
        
    Returns:
        Formatted date string (YYYY-MM-DD)
    """
    return date_obj.strftime('%Y-%m-%d')


def is_date_in_range(date_str: str, start_date: datetime, end_date: datetime) -> bool:
    """Check if a date string falls within the given range.
    
    Args:
        date_str: Date string to check
        start_date: Start of date range
        end_date: End of date range
        
    Returns:
        True if date is in range, False otherwise
    """
    parsed_date = parse_date(date_str)
    if not parsed_date:
        return False
    
    # Normalize to date only (remove time component)
    parsed_date = parsed_date.replace(hour=0, minute=0, second=0, microsecond=0)
    start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = end_date.replace(hour=0, minute=0, second=0, microsecond=0)
    
    return start_date <= parsed_date <= end_date

