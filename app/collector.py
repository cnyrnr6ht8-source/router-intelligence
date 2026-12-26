import json, re, time
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
from app.db import connect

CONFIG = Path("config/products.json")
UA = "RouterIntelligenceMVP/0.2 (respectful public-page monitoring)"

def allowed_by_robots(url):
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
        return rp.can_fetch(UA, url)
    except Exception:
        return False  # fail closed

def parse_price(html, selector=None):
    soup = BeautifulSoup(html, "html.parser")
    candidates = []
    if selector:
        el = soup.select_one(selector)
        if el:
            candidates.append(el.get("content") or el.get_text(" ", strip=True))
    for key in ["product:price:amount", "og:price:amount"]:
        el = soup.find("meta", property=key) or soup.find("meta", attrs={"name": key})
        if el and el.get("content"):
            candidates.append(el["content"])
    for key in ["price", "priceAmount"]:
        el = soup.find("meta", attrs={"itemprop": key})
        if el and el.get("content"):
            candidates.append(el["content"])
    for candidate in candidates:
        match = re.search(r"(?<!\\d)(\\d{1,6}(?:[.,]\\d{1,2})?)(?!\\d)", candidate)
        if match:
            try:
                value = float(match.group(1).replace(",", "."))
                if value > 0:
                    return value
            except ValueError:
                pass
    return None

def collect_listing(listing):
    url = listing.get("url")
    if not url:
        return None, "尚未配置精确商品链接；等待人工确认 ASIN/商品页"
    if not url.startswith("https://"):
        return None, "仅允许 HTTPS 商品页"
    if not allowed_by_robots(url):
        return None, "robots.txt 未允许或无法核验；已跳过"
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=18)
        if r.status_code in (401, 403, 429):
            return None, f"站点拒绝访问（HTTP {r.status_code}）；未尝试绕过"
        r.raise_for_status()
        price = parse_price(r.text, listing.get("price_selector"))
        if price is None:
            return None, "未找到可验证的价格字段；需人工核验页面结构"
        return price, "采集成功；请抽查币种、优惠条件、卖家与商品版本"
    except Exception as e:
        return None, f"采集失败：{type(e).__name__}"

def run_collection():
    items = json.loads(CONFIG.read_text(encoding="utf-8"))
    outcomes = []
    with connect() as c:
        for item in items:
            cur = c.execute("""INSERT OR IGNORE INTO products
                (brand,model,sku,region,wifi_class,bands,notes)
                VALUES (?,?,?,?,?,?,?)""",
                (item["brand"],item["model"],item["sku"],item["region"],
                 item.get("wifi_class"),item.get("bands"),item.get("notes")))
            product = c.execute("SELECT id FROM products WHERE sku=? AND region=?",
                                (item["sku"],item["region"])).fetchone()
            pid = product["id"]
            for source in item.get("listings", []):
                c.execute("""INSERT OR IGNORE INTO listings
                    (product_id,channel,currency,url,price_selector,enabled,notes)
                    VALUES (?,?,?,?,?,?,?)""",
                    (pid,source["channel"],source["currency"],source.get("url") or None,
                     source.get("price_selector") or None,int(source.get("enabled",False)),
                     source.get("notes")))
                listing = c.execute("SELECT * FROM listings WHERE product_id=? AND channel=?",
                                    (pid,source["channel"])).fetchone()
                if not source.get("enabled",False):
                    continue
                price, note = collect_listing(source)
                status = "ok" if price is not None else "unavailable"
                c.execute("""INSERT INTO price_snapshots
                    (listing_id,price,currency,status,source_url,confidence,note)
                    VALUES (?,?,?,?,?,?,?)""",
                    (listing["id"],price,source["currency"],status,source.get("url"),
                     "medium" if price is not None else "none",note))
                outcomes.append({"brand":item["brand"],"model":item["model"],
                    "channel":source["channel"],"status":status,"price":price,"note":note})
                time.sleep(2)
    return outcomes
