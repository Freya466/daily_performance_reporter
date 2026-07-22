# mini_reporter

A clean, modular data reporting pipeline designed to automatically fetch, normalize, and format daily metrics into executive-ready dashboards. It compiles data dynamically into responsive HTML emails and PDF attachments, archiving a permanent record in storage before securely distributing the packages to end-users.

## Workflow Architecture
The project utilizes a decoupled, layered architecture to maintain clear segregation of duties across all processing components:

```
    [main]
      │
      ▼
[ Scheduler ]
      │
      ▼
 ┌───────── Orchestrator (pipeline.py) ──────────────────────────────────────────┐
 │                                                                               │
 │  1. Data Fetching       [ Data Layer ] ──> Fetch Raw Data from Data Sources   │
 │                                                   │                           │
 │  2. Normalization       [ Data Layer ] ──> Cleans, Scales & Parses Metrics   │
 │                                                   │                           │
 │  3. Formatting          [ Formatter ]  ──> Compiles HTML via Config Template  │
 │                                        ──> Translates HTML to Binary PDF File │
 │                                                   │                           │
 │  4. Archiving           [ Storage ]    ──> Persists Timestamps (.html / .pdf) │
 │                                                   │                           │
 │  5. Delivery            [ Dist. Layer] ──> Dispatches MIME Bundles via SMTP   │
 │                                                                               │
 └───────────────────────────────────────────────────────────────────────────────┘
```

---

# Prerequisites & Installation

## System Requirements

* Python 3.10 or higher
* wkhtmltopdf: System utility required by the PDF renderer to convert HTML streams into documents via headless command interfaces.

## Setup Instructions

   1. Install System Dependencies
      * macOS (Homebrew): brew install wkhtmltopdf
      * Ubuntu/Debian: sudo apt-get update && sudo apt-get install -y wkhtmltopdf
      * Windows: Download the official installer from the [wkhtmltopdf downloads page](https://wkhtmltopdf.org/downloads.html) and add its /bin directory path to your system's environment variables.

   2. Clone and Navigate to Project Location
   
   ```
   git clone https://github.com
   cd mini_reporter
   ```

   3. Configure Settings
   - Open src/config/distribution.yaml
   - Open src/config/scraper.yaml (base URL / endpoint paths for the metrics site; confirm login_path and field_map against the real API before first live run)
   - Create a credentials.yaml
   - Input your operational mailing and metrics-site login settings:
   
   ```
   distribution.yaml

   enabled_channels:
      - email
   email:
     sender: reports@yourcompany.com
     recipients:
       - reports@example.com
     run_time: "9:00"
   retry:
      max_attempts: 3
      delay_seconds: 10
   delivery_timeout_seconds: 120

   credentials.yaml
   email:
     smtp_server: "://yourprovider.com"
     smtp_port: 587
     smtp_username: your_username_here
     smtp_password: your_password_here
   scraper:
     email: your_scraper_login_email_here
     password: your_scraper_password_here
   ```

   Data source: the pipeline pulls daily NAV data live from the company metrics site (`src/data/metrics_scraper.py`), logging in with the `scraper` credentials above and normalizing the result before formatting. The Quant L/S sections have no upstream source yet and render as empty placeholders. A mock `DataSource` (`src/data/data_source.py`) is kept for local dev/testing without live site access.

## Report formatting

Specifics documented in docs/report_spec.md

### Overview

Products are organized by:

- Split into 3 title chunks grouped by strategy type: 事件驱动 , 混合策略, 指数增强

- Within each title chunk, split into mini-tables by strategy structure, ordered alphabetically: 打板, 强势股, 衍生品复合策略, etc.

- Within each strategy structure mini-table, order via nav dates, from furthest in the past to most recent.

---

# Usage

## Running the Pipeline Manually
To execute the pipeline directly and generate a sample test report package, run the top-level execution file:

```
python main.py
```
Follow terminal menu options for either infinite scheduled reporting, or one-time manual execution.
Change scheduled runtime in distributin.yaml

## Automation & Scheduling (Linux Cron Example)
To configure this pipeline to run automatically every day at 6:00 AM server time, add an entry to your system's crontab environment:

   1. Open your cron editor:
   
   ```
   crontab -e
   ```

   2. Insert the execution entry mapping to your installation paths:
   
   ```
   0 6 * * * /usr/bin/python3 /path/to/mini_reporter/main.py >> /path/to/mini_reporter/archive/cron_execution.log 2>&1
   ```

---
