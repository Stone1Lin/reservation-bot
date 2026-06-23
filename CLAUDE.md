# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A restaurant reservation monitoring bot that checks availability across multiple reservation platforms (Feastogether, ezTable, Taiping Mountain, Inline) and sends Discord notifications when slots become available. Built with Python, Selenium, and web scraping techniques.

## Common Commands

### Setup and Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp env.example .env
# Then edit .env with your configuration
```

### Running the Bot
```bash
# Check all services
python main.py

# Check specific service
python main.py --service feastogether
python main.py --service eztable
python main.py --service taiping_mountain
python main.py --service inline

# Check specific restaurant (for feastogether)
python main.py --service feastogether --restaurant "新莊饗饗"

# Check specific store (for inline)
python main.py --service inline --store taipei_hanlai
python main.py --service inline --store kaohsiung_hanshin

# Disable notifications during testing
python main.py --no-notification
```

### Development and Testing
```bash
# Test specific service
python test_bot.py

# Test inline service
python test_inline.py
python simple_inline_test.py
python quick_test_inline.py
```

## Architecture

### Inheritance Structure

All reservation services inherit from `BaseReservationService` (abstract base class):

```
BaseReservationService (services/base_service.py)
├── FeastogetherService (services/feastogether_service.py)
├── EzTableService (services/eztable_service.py)
├── TaipingMountainService (services/taiping_mountain_service.py)
└── InlineService (services/inline_service.py)
```

Each service must implement:
- `check_availability()` - Returns list of available dates/times
- `make_reservation(date, time, **kwargs)` - Performs actual reservation

The base class provides:
- `process_availability(send_notification)` - Orchestrates checking and notification sending
- `_send_availability_notifications(availability_data)` - Handles Discord notifications
- Date parsing and formatting utilities

### Service Registration

Services are registered in `main.py` in the `ReservationBot.__init__()` method:

```python
self.services = {
    'feastogether': FeastogetherService,
    'eztable': EzTableService,
    'taiping_mountain': TaipingMountainService,
    'inline': InlineService
}
```

### Configuration Management

Uses Pydantic for configuration validation:
- `config.py` - Main configuration using `pydantic_settings.BaseSettings`
- `.env` file - Environment variables (Discord webhook, credentials, service settings)
- `RESTAURANT_CONFIGS` - Restaurant-specific configurations (store IDs)
- `DINING_PERIODS` - Dining period mappings (午餐→lunch, 晚餐→dinner, etc.)

### Key Modules

**Utils:**
- `utils/logger.py` - Loguru-based logging (console + rotating file logs in `logs/`)
- `utils/notifications.py` - Discord webhook notifications via `NotificationService`
- `utils/helpers.py` - Helper functions like `transfer_date()` for weekday conversion

**Services:**
- Each service uses different scraping techniques (Selenium, HTTP requests)
- Services handle their own authentication and session management
- Return standardized availability data format: `List[Dict[str, Any]]`

### Data Flow

1. `main.py` creates `ReservationBot` instance
2. Bot invokes service's `process_availability()`
3. Service calls `check_availability()` (implemented by each service)
4. Base class groups and formats availability data by month
5. Notifications sent via `NotificationService.send_discord_notification()`
6. Results returned and printed as summary

## Adding New Reservation Services

1. Create new service file in `services/` directory
2. Inherit from `BaseReservationService`
3. Implement required abstract methods:
   - `check_availability()` - Must return `List[Dict[str, Any]]` with format:
     ```python
     [{'date': 'YYYY-MM-DD', 'times': [...], 'additional_info': '...'}]
     ```
   - `make_reservation(date, time, **kwargs)` - Return `bool` for success/failure
4. Register service in `main.py` `ReservationBot.services` dict
5. Add command-line option in argparse choices if needed
6. Add environment variables to `config.py` and `env.example`

## Important Technical Details

### Selenium Configuration
- Uses `webdriver-manager` for automatic ChromeDriver management
- Headless mode controlled by `SELENIUM_HEADLESS` environment variable
- Default timeout: 10 seconds (configurable via `SELENIUM_TIMEOUT`)

### Date Handling
- Base service supports multiple date formats: `YYYY-MM-DD`, `YYYY/MM/DD`, `MM-DD`, `MM/DD`, single digits
- Automatically groups dates by month for notifications
- Uses `transfer_date()` to convert dates to Chinese weekday format (週一, 週二, etc.)

### Notification Format
Discord notifications are grouped by month and include:
- Service name and availability emoji
- Dates grouped by month in format: `YYYY-MM: [DD (週X), DD (週X), ...]`
- Room type or additional info if applicable

### Logging
- Console logs: INFO level with color formatting
- File logs: DEBUG level in `logs/reservation_bot_{date}.log`
- Rotates daily, retains 30 days, compresses old logs to .zip
- Each service logs with service-specific context binding

## Configuration Notes

### Required Environment Variables
- `DISCORD_WEBHOOK_URL` - Discord webhook for notifications
- Service-specific credentials (phone, password for Feastogether, etc.)

### Restaurant/Store IDs
Feastogether restaurant configurations are in `RESTAURANT_CONFIGS`:
- 新莊饗饗: S2212290068
- 天母旭集: S2308240001
- UP (URBAN PARADISE): S2507090001

## Testing Considerations

- Use `--no-notification` flag to prevent Discord spam during development
- Test files exist for different services (test_bot.py, test_inline.py, etc.)
- OCR functionality (pytesseract) requires Tesseract installation for captcha handling
