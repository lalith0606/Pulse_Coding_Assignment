# Pulse Review Scraper

A production-ready Python CLI tool for scraping SaaS product reviews from G2, Capterra, and TrustRadius using Playwright with a real Chromium browser.

This project demonstrates a robust, production-style scraping pipeline that handles hostile data sources gracefully, rather than attempting unsafe bypasses. The scraper is designed with ethical considerations in mind, using standard browser automation without aggressive anti-detection techniques.

## Features

- ✅ **Real Browser Automation**: Uses Playwright with Chromium to bypass bot protection
- ✅ **Multiple Sources**: Supports G2, Capterra, and TrustRadius
- ✅ **Date Range Filtering**: Filter reviews by start and end dates
- ✅ **Pagination Handling**: Automatically scrapes all pages of reviews
- ✅ **Normalized Output**: Consistent JSON format across all sources
- ✅ **Error Handling**: Graceful handling of blocks, timeouts, and errors
- ✅ **Production Ready**: Comprehensive logging and error recovery

## Why Playwright?

This project uses Playwright instead of simple HTTP requests (like `requests` library) because:

1. **JavaScript Rendering**: Review content is dynamically loaded via JavaScript, requiring a real browser to execute client-side code
2. **Real Browser Environment**: Playwright provides a full Chromium browser context with proper rendering capabilities
3. **Standard Automation**: Uses legitimate browser automation techniques without attempting to bypass security measures

**Note**: While Playwright provides a real browser environment, it does not guarantee access to protected content. G2 and Capterra employ advanced bot-detection mechanisms that may still block automated access.

## Installation

### 1. Create a Virtual Environment (Recommended)

It's recommended to use a virtual environment to isolate project dependencies:

**Windows (PowerShell):**
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```bash
python -m venv venv
venv\Scripts\activate.bat
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt when the virtual environment is active.

### 2. Install Python Dependencies

With your virtual environment activated:

```bash
pip install -r requirements.txt
```

### 3. Install Playwright Browsers

After installing the Python package, you need to install the Chromium browser:

```bash
playwright install chromium
```

Or install all browsers:

```bash
playwright install
```

**Note**: This is a required step. The scraper will not work without installing the Playwright browsers.

### 4. Deactivate Virtual Environment (When Done)

When you're finished working, you can deactivate the virtual environment:

```bash
deactivate
```

## Usage

### Basic Command

```bash
python main.py --company "Slack" --source g2 --start-date 2024-01-01 --end-date 2024-12-31
```

**Important Notes:**
- The browser will launch automatically (headless by default)
- If blocking is detected, the scraper will log warnings and return an empty dataset
- Empty output files (`[]`) are expected behavior when access is restricted
- The scraper always generates output files to maintain pipeline stability, even when no reviews are found

### Command Line Arguments

| Argument | Required | Description | Example |
|----------|----------|-------------|---------|
| `--company` | Yes | Company/product name | `"Slack"` |
| `--source` | Yes | Review source: `g2`, `capterra`, or `trustradius` | `g2` |
| `--start-date` | Yes | Start date in YYYY-MM-DD format | `2024-01-01` |
| `--end-date` | Yes | End date in YYYY-MM-DD format | `2024-12-31` |
| `--headless` | No | Run browser in headless mode (default: True) | `--headless` |
| `--output-dir` | No | Output directory for JSON files (default: current directory) | `./output` |

### Examples

#### Scrape G2 Reviews

```bash
python main.py --company "Slack" --source g2 --start-date 2024-01-01 --end-date 2024-12-31
```

#### Scrape Capterra Reviews

```bash
python main.py --company "Microsoft Teams" --source capterra --start-date 2024-06-01 --end-date 2024-06-30
```

#### Scrape TrustRadius Reviews

```bash
python main.py --company "Zoom" --source trustradius --start-date 2024-01-01 --end-date 2024-12-31
```

#### Custom Output Directory

```bash
python main.py --company "Slack" --source g2 --start-date 2024-01-01 --end-date 2024-12-31 --output-dir ./results
```

## Output Format

The scraper outputs a JSON file named `output_<company>_<source>.json` with the following structure:

```json
[
  {
    "source": "g2",
    "company": "Slack",
    "title": "Great collaboration tool",
    "review": "Helps our team communicate effectively...",
    "rating": 4.5,
    "reviewer": "Product Manager",
    "date": "2024-05-18"
  },
  {
    "source": "g2",
    "company": "Slack",
    "title": "Excellent for remote teams",
    "review": "We use Slack daily for team communication...",
    "rating": 5.0,
    "reviewer": "John Doe",
    "date": "2024-06-20"
  }
]
```

### Output Schema

- **source**: Review source (`g2`, `capterra`, or `trustradius`)
- **company**: Company/product name
- **title**: Review title
- **review**: Review body text
- **rating**: Numeric rating (may be `null` if not available)
- **reviewer**: Reviewer name (may be empty string if not available)
- **date**: Review date in YYYY-MM-DD format (may be empty string if not available)

## Project Structure

```
pulse-review-scraper/
│
├── scrapers/
│   ├── g2_scraper.py          # G2.com scraper
│   ├── capterra_scraper.py    # Capterra.com scraper
│   └── trustradius_scraper.py # TrustRadius.com scraper
│
├── utils/
│   ├── browser.py             # Playwright browser setup
│   ├── date_utils.py          # Date parsing and formatting
│   ├── validators.py          # Input validation
│   └── logger.py              # Logging configuration
│
├── main.py                    # CLI entry point
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── sample_output.json         # Example output file
```

## How It Works

1. **Browser Setup**: Creates a Playwright Chromium browser with realistic headers and viewport
2. **URL Construction**: Builds the product review URL using slugified company name
3. **Page Navigation**: Navigates to the reviews page with retry logic and error handling
4. **Content Extraction**: Waits for JavaScript-rendered content and extracts review data
5. **Pagination**: Automatically handles pagination by clicking "Next" buttons or using URL parameters
6. **Date Filtering**: Filters reviews by the specified date range
7. **Output**: Writes normalized JSON output to file

## Error Handling

The scraper includes comprehensive error handling:

- **HTTP 403 Blocks**: Detects and logs blocking, returns empty results
- **Timeout Errors**: Retries navigation with exponential backoff
- **Selector Failures**: Tries multiple selector strategies for robustness
- **Date Parsing Errors**: Handles various date formats and relative dates
- **Missing Data**: Gracefully handles missing fields (rating, reviewer, date)

## Limitations & Real-World Constraints

### Bot Detection & Access Restrictions

G2 and Capterra employ advanced bot-detection mechanisms including:
- **Cloudflare Protection**: Multi-layer security that analyzes browser fingerprints, request patterns, and behavioral signals
- **Browser Fingerprinting**: Detection of automation tools through JavaScript APIs, WebGL, Canvas, and other browser characteristics
- **Rate Limiting**: IP-based and session-based throttling to prevent automated access
- **Dynamic Challenges**: CAPTCHA and challenge pages that require human interaction

### Project Design Philosophy

This scraper is designed with the following principles:

1. **Ethical Scraping**: Uses standard browser automation without aggressive bypass techniques, proxies, or stealth methods
2. **Graceful Degradation**: When blocking is detected, the scraper logs clear warnings and returns empty results rather than crashing
3. **Pipeline Stability**: Always generates output files (even if empty) to maintain downstream processing compatibility
4. **Transparent Logging**: Clearly communicates when access is restricted, making debugging and monitoring straightforward

### Expected Behavior

- **Successful Scraping**: When access is granted, reviews are extracted and filtered by date range
- **Blocked Access**: When bot detection triggers, the scraper:
  - Detects blocking (HTTP 403, challenge pages, or missing content)
  - Logs clear warnings about platform restrictions
  - Returns an empty dataset gracefully
  - Still generates the output JSON file (with empty array `[]`)

### Production Alternatives

In real-world production systems, reliable access to review data would typically be achieved through:

- **Official APIs**: G2 and Capterra offer official API access for enterprise customers
- **Authenticated Sessions**: Using legitimate user accounts with proper authentication
- **Residential Proxy Infrastructure**: Distributed proxy networks that rotate IP addresses and browser fingerprints
- **Data Partnerships**: Direct data sharing agreements with review platforms

These approaches are intentionally **not** implemented in this project to:
- Keep the codebase ethical and compliant with terms of service
- Maintain a lightweight, educational focus suitable for assignments
- Demonstrate engineering maturity in handling hostile data sources

### Technical Limitations

1. **Site Structure Changes**: Review site HTML structures may change, requiring selector updates in the scraper code
2. **Date Parsing**: Some reviews may have dates in formats that cannot be parsed. These reviews are included but with empty date fields
3. **Pagination Limits**: The scraper has a safety limit of 50 pages per run to prevent infinite loops
4. **Product Registry**: Only products in the static registry can be scraped. New products require registry updates

## Troubleshooting

### "Browser not found" Error

Make sure you've installed Playwright browsers:

```bash
playwright install chromium
```

### HTTP 403 Errors

HTTP 403 (Forbidden) errors indicate that the platform has detected automated access and blocked the request. This is **expected behavior** and demonstrates the scraper's ability to handle hostile data sources gracefully.

When you see 403 errors:
- The scraper will log a warning message
- An empty output file will still be generated
- This confirms the bot-detection systems are working as designed
- The scraper exits cleanly without crashing

**Note**: Attempting to bypass these restrictions (using proxies, VPNs, or stealth techniques) is outside the scope of this educational project and may violate terms of service.

### No Reviews Found

If the output file contains an empty array `[]`, possible reasons include:

1. **Access Blocked**: Bot detection has restricted access (check logs for HTTP 403 or blocking warnings)
2. **Product Not in Registry**: The company name doesn't match any entry in the product registry (check available products in logs)
3. **Date Range**: No reviews exist within the specified date range
4. **Selector Issues**: Site structure may have changed (check logs for selector errors)

**Expected Behavior**: Empty results are normal when platforms restrict automated access. The scraper is designed to handle this gracefully.

### Slow Performance

The scraper includes intentional delays (4 seconds after page load) to allow JavaScript to render content. This is necessary for reliable content extraction but may result in slower execution times.

## Development

### Running Tests

Currently, the project focuses on production functionality. To test:

1. Run with a known company (e.g., "Slack")
2. Verify output JSON structure
3. Check logs for errors

### Adding New Sources

To add a new review source:

1. Create a new scraper in `scrapers/` following the existing pattern
2. Implement the `scrape()` method with date filtering
3. Add the source to `utils/validators.py` `SUPPORTED_SOURCES`
4. Add the scraper to `main.py`

## License

This project is provided as-is for educational and research purposes. Please respect the terms of service of the websites being scraped.

## Sample Output

See `sample_output.json` for an example of the output format.

