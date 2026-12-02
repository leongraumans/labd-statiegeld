# Installation Guide

## Requirements

- Raspberry Pi (3/4/5) with Raspberry Pi OS
- USB barcode scanner
- Python 3.14 (uv installs it automatically)
- [uv](https://docs.astral.sh/uv/) package manager
- [Task](https://taskfile.dev/) task runner (optional, but recommended)

## Local development (Mac/Linux)

```bash
# Install dependencies
uv sync

# Start the dev server (uses a development-only API key unless .env sets one)
task dev

# In another terminal, simulate some scans
task fake-scan -- --count 10
# or add a specific barcode:
task scan -- --barcode 5449000000996

# Open http://localhost:8000 for the overview
# Open http://localhost:8000/admin for the admin panel
```

## Raspberry Pi setup

### 1. Install system dependencies

```bash
sudo apt update && sudo apt install -y python3 python3-pip git
```

### 2. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. Clone the project

```bash
cd /home/pi
git clone <your-repo-url> statiegeld
cd statiegeld
```

### 4. Install Python dependencies

```bash
# The scanner extra installs evdev (Linux only)
uv sync --extra scanner
```

### 4b. Configure secrets

```bash
cp .env.example .env
chmod 600 .env
# Generate an API key and paste it into .env:
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Both services read `.env` from the project directory. The web service refuses to start
without an `API_KEY`.

### 5. Find your barcode scanner device

Plug in the USB barcode scanner, then:

```bash
task find-scanner
# or: uv run statiegeld-scanner --list
```

This will show something like:

```
/dev/input/event0: HID 1234:5678 (usb-0000:01:00.0-1.2/input0)
```

Note the `/dev/input/eventX` path for your scanner.

### 6. Update the service files

Edit both `systemd/statiegeld-web.service` and `systemd/statiegeld-scanner.service` before copying them. Update the following fields to match your setup:

- `User` — your Pi username (e.g. `pi`); the scanner runs as this user with the `input` group
- `WorkingDirectory` — the full path to the cloned repo (e.g. `/home/pi/Projects/labd-statiegeld`)
- `ExecStart` — must point to the `.venv/bin/` inside that same directory
- `--device` (scanner only) — the correct device path for your barcode scanner

Use `uv run statiegeld-scanner --list` to find the correct device path.

#### Admin authentication (optional)

The `/admin` panel is open by default. To require a login, set **both**
`ADMIN_USERNAME` and `ADMIN_PASSWORD` in `.env`, plus a `SECRET_KEY` so logins survive restarts:

```ini
ADMIN_USERNAME=admin
ADMIN_PASSWORD=a-strong-password
SECRET_KEY=<output of secrets.token_urlsafe(32)>
```

If either is left empty, the login is skipped and `/admin` is accessible
without credentials.

### 7. Install and start services

First, install task:

```bash
curl -1sLf 'https://dl.cloudsmith.io/public/task/task/setup.deb.sh' | sudo -E bash
sudo apt install task
```

Then:

```bash
task install-services
```

Or manually:

```bash
sudo cp systemd/statiegeld-web.service /etc/systemd/system/
sudo cp systemd/statiegeld-scanner.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable statiegeld-web statiegeld-scanner
sudo systemctl start statiegeld-web statiegeld-scanner
```

### 8. Verify

```bash
# Check service status
task status

# Check logs (both services, or use task logs-web / task logs-scanner)
task logs
```

The web interface is now available at `http://<pi-ip>:8000`.

## Usage

### Day-to-day

Just scan items with the barcode scanner. Each scan is automatically registered.

### Monthly overview (when Albert Heijn comes by)

1. Open `http://<pi-ip>:8000` in a browser
2. The overview page shows: cans, bottles, and total deposit amount
3. Click **Print** to print the overview
4. Click **Close session** to start a new period

### Managing products

- **Web UI**: go to `/products` to add new products
- **Admin panel**: go to `/admin` to view/edit/delete any record

### Useful commands

```bash
# View service logs
task logs-scanner

# Restart services after code changes
task restart

# Add a scan manually (server must be running)
task scan -- --barcode 5449000000996

# Simulate 20 random scans
task fake-scan -- --count 20

# Reset the database
task reset_db
task restart
```

## Troubleshooting

### Scanner not working

- Check the device path: `uv run statiegeld-scanner --list`
- The scanner service needs the `input` group for `/dev/input` access (`SupplementaryGroups=input`)
- `evdev is not installed`: run `uv sync --extra scanner`
- Check logs: `sudo journalctl -u statiegeld-scanner -f`

### Unknown barcodes

When a barcode is not in the database or on Open Food Facts, it is stored as an UNKNOWN product
(no deposit) and shown in a warning bar. Fix its type via `/admin`, or add products via `/products`.

### Database issues

```bash
# Nuclear option: reset everything
task reset_db
task restart
```
