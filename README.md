# Statiegeld Tracker

Deposit refund tracker for Lab Digital. Scans cans and bottles via a USB barcode scanner
on a Raspberry Pi, keeps count, and provides a printable overview each month.

![Statiegeld Tracker](src/statiegeld/static/image.png)

## Stack

- **Python 3.14**, managed with **uv**
- **FastAPI** + **Pydantic v2** + **SQLite** (SQLAlchemy 2, typed models)
- **Jinja2** templates with Lab Digital branding
- **SQLAdmin** panel at `/admin`
- **Open Food Facts** API for automatic product lookup
- **evdev** for USB barcode scanner input (Linux/Pi only)
- **ruff**, **ty** and **pytest** for linting, type checking and tests

## Quick start

```bash
task install    # Install dependencies
task dev        # Start dev server at http://localhost:8000
task check      # Lint, type-check and run the tests
```

## Commands

| Command                        | Description                       |
| ------------------------------ | --------------------------------- |
| `task install`                 | Install dependencies              |
| `task dev`                     | Start development server          |
| `task scan -- --barcode <ean>` | Add a single scan                 |
| `task fake-scan -- --count 10` | Simulate random scans             |
| `task seed`                    | Seed database with known products |
| `task reset_db`                | Delete the database               |
| `task lint`                    | Ruff + ty                         |
| `task test`                    | Run the test suite                |
| `task check`                   | Lint and test                     |

## Service management (Raspberry Pi)

| Command                   | Description                              |
| ------------------------- | ---------------------------------------- |
| `task install-services`   | Install & start the systemd services     |
| `task restart`            | Restart both services (after changes)    |
| `task start`              | Start both services                      |
| `task stop`               | Stop both services                       |
| `task status`             | Show status of both services             |
| `task logs`               | Follow logs for both services            |
| `task logs-web`           | Follow logs for the web service          |
| `task logs-scanner`       | Follow logs for the scanner service      |
| `task uninstall-services` | Stop, disable & remove the services      |
| `task find-scanner`       | List input devices to find the scanner   |

## How it works

1. **Barcode scanner** (`scanner.py`) runs as a background service, reads the USB
   device, and POSTs each barcode to the API
2. **Product lookup**: local DB first, then Open Food Facts, then saved as UNKNOWN
3. **Web UI**: overview page with totals, printable for monthly Albert Heijn pickup
4. **Admin** (`/admin`): manage products, sessions, and scans. Fix UNKNOWN product types
   here

## Configuration

Settings are read from environment variables or a `.env` file in the project root (see
[`.env.example`](.env.example)).

| Variable         | Default                          | Description                                    |
| ---------------- | -------------------------------- | ---------------------------------------------- |
| `API_KEY`        | _required_ (min. 16 chars)       | Shared secret for the scan API (`X-Api-Key`)   |
| `ADMIN_USERNAME` | empty                            | Set together with the password to protect /admin |
| `ADMIN_PASSWORD` | empty                            | Admin panel password                           |
| `SECRET_KEY`     | random per process               | Signs the admin session cookie                 |
| `API_URL`        | `http://localhost:8000/api/scan` | Where the scanner sends barcodes               |
| `DATABASE_PATH`  | `./statiegeld.db`                | SQLite database file                           |

`task dev` and the fake scanner fall back to a development-only API key when none is set.

## Raspberry Pi deployment

See [INSTALL.md](INSTALL.md) for full setup instructions.
