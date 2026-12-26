#!/usr/bin/env python3
"""Respectful, free-source-first router price collector for GitHub Actions."""
import json, re, time, urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "products.json"
DATA = ROOT / "data" / "market_data.json"
HISTORY = ROOT / "data" / "price_history.json"
UA = "RouterIntelligenceMarketWatch/1.0 (public-market-research; respectful)"

def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def robots_allowed(url):
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        req = Request(robots_url, headers={"User-Agent": UA})
        with urlopen(req, timeout=12) as response:
            content = response.read(256_000).decode("utf-8", errors="replace")
        parser = urllib.robotparser.RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(content.splitlines())
        return parser.can_fetch(UA, url), "robots.txt checked"
    except Exception as exc:
        return False, f"robots.txt unavailable; fail-closed ({type(exc).__name__})"

def numeric_price(value):
    if value is None:
        return None
    match = re.fullmatch(r"\s*(\d{1,7}(?:[.,]\d{1,2})?)\s*", str(value).strip())
    if not match:
        return None
    try:
        price = float(match.group(1).replace(",", "."))
        return price if price > 0 else None
    except ValueError:
        return None

def extract_price(html):
    patterns = [
        r'<meta[^>]+(?:property|name)=["\'](?:product:price:amount|og:price:amount)["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+itemprop=["\']price["\'][^>]+content=["\']([^"\']+)["\']',
        r'"price"\s*:\s*"?(\d{1,7}(?:[.,]\d{1,2})?)"?',
    ]
    for pattern in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE)
        if match:
            price = numeric_price(match.group(1))
            if price is not None:
                return price
    return None

def collect(listing):
    url = (listing.get("url") or "").strip()
    if not url:
        return {"status": "not_configured", "note": "No exact product URL configured"}
    if not url.startswith("https://"):
        return {"status": "skipped", "note": "Only HTTPS product pages are permitted"}
    allowed, robots_note = robots_allowed(url)
    if not allowed:
        return {"status": "skipped", "note": robots_note}
    try:
        req = Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
        with urlopen(req, timeout=18) as response:
            html = response.read(2_500_000).decode("utf-8", errors="replace")
        price = extract_price(html)
        if price is None:
            return {"status": "price_not_found", "note": "No reliable structured price field found"}
        return {"status": "ok", "price": price, "note": robots_note}
    except HTTPError as exc:
        code = exc.code
        return {"status": "blocked" if code in (401, 403, 429) else "error",
                "note": f"HTTP {code}; no bypass attempted"}
    except (URLError, TimeoutError) as exc:
        return {"status": "error", "note": f"Network error: {type(exc).__name__}"}
    except Exception as exc:
        return {"status": "error", "note": f"Collection error: {type(exc).__name__}"}

def main():
    products = json.loads(CONFIG.read_text(encoding="utf-8"))
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
    now = utc_now()
    observations, current_products = [], []
    for product in products:
        product_id = f"{product['brand']}|{product['sku']}|{product['region']}"
        listing_rows = []
        for listing in product.get("listings", []):
            result = {"status": "disabled", "note": listing.get("notes", "Source disabled")}
            if listing.get("enabled"):
                result = collect(listing)
            row = {"channel": listing.get("channel"), "currency": listing.get("currency"),
                   "url": listing.get("url") or "", "enabled": bool(listing.get("enabled")),
                   "status": result.get("status"), "note": result.get("note", ""),
                   "latest_price": result.get("price"), "checked_at": now}
            listing_rows.append(row)
            observation = {"product_id": product_id, "brand": product["brand"],
                "model": product["model"], "sku": product["sku"], "region": product["region"],
                "channel": row["channel"], "currency": row["currency"],
                "price": result.get("price"), "status": result.get("status"),
                "note": result.get("note", ""), "source_url": row["url"], "checked_at": now}
            observations.append(observation)
            if result.get("status") == "ok":
                history.append(observation)
            if listing.get("enabled"):
                time.sleep(2)
        current_products.append({"product_id": product_id, "brand": product["brand"],
            "model": product["model"], "sku": product["sku"], "region": product["region"],
            "wifi_class": product.get("wifi_class", ""), "bands": product.get("bands", ""),
            "notes": product.get("notes", ""), "listings": listing_rows,
            "latest_price_count": sum(1 for x in listing_rows if x.get("latest_price") is not None)})
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({"generated_at": now, "timezone": "UTC",
        "source_policy": "Public pages only; robots.txt fail-closed; no access-control bypass; no paid price API.",
        "products": current_products, "latest_observations": observations},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Products:", len(current_products), "source checks:", len(observations),
          "successful price observations:", sum(1 for x in observations if x["status"] == "ok"))

if __name__ == "__main__":
    main()
