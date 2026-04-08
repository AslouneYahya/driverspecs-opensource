# DriverSpecs

A live vehicle specs lookup tool — find the exact wiper blade size for any car, truck, or SUV. Covers 30,000+ vehicles from 1990 to 2026.

**Live site:** [driverspecs.com](https://driverspecs.com)

---

## What it does

Users select their vehicle's year, make, and model to instantly get:
- Driver and passenger wiper blade sizes (in inches)
- Rear wiper size (when applicable)
- Connector type
- Affiliate shopping links to buy the right blades

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Java 17, Spring Boot 3, Thymeleaf |
| Data | CSV flat-file loaded into memory at startup |
| Frontend | Vanilla HTML/CSS/JS |
| Infrastructure | Docker, Nginx (reverse proxy + SSL), Let's Encrypt |
| Data pipeline | Python 3 |

---

## Project structure

```
src/
  main/
    java/com/driverspecs/
      DriverSpecsApplication.java       # Entry point
      controller/WebController.java     # Route handling
      service/WiperDataService.java     # Data loading & lookup logic
      config/RateLimitingConfig.java    # Per-IP rate limiting (Bucket4j)
    resources/
      templates/                        # Thymeleaf HTML templates
      data/wiper-data.csv               # Vehicle wiper specs (~30k rows)
      application.yml                   # App config
      affiliate-config.yml              # Retailer affiliate links config

pipeline/
  detect_anomalies.py                   # Flags suspicious CSV entries
  auto_heal.py                          # Auto-corrects anomalies
  multi_source_validator.py             # Cross-validates against 3 external sources

Dockerfile                              # Multi-stage build (Maven -> JRE Alpine)
docker-compose.yml                      # App + Nginx + Certbot
```

---

## Data pipeline

The wiper dataset is large and was sourced from multiple places, so accuracy mattered. I built a Python pipeline to clean and validate it:

**1. `detect_anomalies.py`**
Scans the CSV and flags entries that look wrong based on generational patterns — e.g. a single year with wildly different sizes surrounded by consistent data on both sides.

**2. `auto_heal.py`**
Auto-corrects anomalies using two rules:
- *Sandwiched runs* — 1-2 years surrounded by the same sizes on both sides get corrected to match
- *Dominant pair deviation* — entries differing by 2+ inches from the model's historical dominant size get corrected

**3. `multi_source_validator.py`**
Cross-checks entries against 3 external wiper size websites using weighted consensus voting, with parallel requests and local caching. Outputs a corrections CSV for review.

---

## Key design decisions

**Flat-file over a database** — the dataset is read-only and fits comfortably in memory. Loading the CSV at startup into HashMaps gives sub-millisecond lookups with zero DB overhead.

**No JS framework** — the site is mostly static content with light interactivity. Vanilla JS keeps things fast and dependency-free.

**Python for data work** — the pipeline scripts are standalone tools, not part of the app. They run locally when the dataset needs to be updated or re-validated.

---

## Running locally

**Prerequisites:** Java 17+, Maven 3.9+

```bash
mvn spring-boot:run
# -> http://localhost:8080
```

**With Docker:**

```bash
docker compose up --build
```

---

## Environment variables

| Variable | Description |
|---|---|
| `SPRING_PROFILES_ACTIVE` | `prod` for production |
| `SERVER_PORT` | App port (default `8080`) |
| `GOOGLE_ANALYTICS_ID` | GA4 measurement ID |
| `GOOGLE_ADSENSE_PUBLISHER_ID` | AdSense publisher ID |
| `DOMAIN_NAME` | Your domain |
| `AMAZON_AFFILIATE_TAG` | Amazon affiliate tag |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | Per-IP rate limit (default `100`) |
