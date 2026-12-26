from pathlib import Path
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, HttpUrl
from apscheduler.schedulers.background import BackgroundScheduler
from app.db import init_db, connect
from app.collector import run_collection

app = FastAPI(title="Router Intelligence MVP", version="0.2.0")
scheduler = BackgroundScheduler(timezone="UTC")

class ProductIn(BaseModel):
    brand: str
    model: str
    sku: str
    region: str
    wifi_class: str = ""
    bands: str = ""
    notes: str = ""

class ListingIn(BaseModel):
    channel: str
    currency: str
    url: HttpUrl | None = None
    enabled: bool = False
    price_selector: str = ""
    notes: str = ""

class ManualPriceIn(BaseModel):
    price: float
    currency: str
    price_type: str = "regular"
    source_url: HttpUrl | None = None
    note: str = "人工核验录入"
    confidence: str = "medium"

@app.on_event("startup")
def startup():
    init_db()
    # Daily run at 04:00 UTC; disabled sources remain untouched.
    if not scheduler.running:
        scheduler.add_job(run_collection, "cron", hour=4, minute=0, id="daily-collection", replace_existing=True)
        scheduler.start()

@app.on_event("shutdown")
def shutdown():
    if scheduler.running:
        scheduler.shutdown(wait=False)

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("app/static/index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status":"ok","scheduler":"daily 04:00 UTC","paid_price_api":False,"version":"0.2.0"}

@app.get("/api/products")
def products():
    with connect() as c:
        rows = c.execute("""SELECT p.*,
            (SELECT COUNT(*) FROM listings l WHERE l.product_id=p.id) AS listing_count,
            (SELECT COUNT(*) FROM price_snapshots s JOIN listings l ON l.id=s.listing_id
             WHERE l.product_id=p.id AND s.status='ok') AS valid_price_count
            FROM products p ORDER BY brand,model""").fetchall()
        return [dict(r) for r in rows]

@app.post("/api/products")
def add_product(p: ProductIn):
    with connect() as c:
        try:
            cur = c.execute("""INSERT INTO products
                (brand,model,sku,region,wifi_class,bands,notes) VALUES (?,?,?,?,?,?,?)""",
                (p.brand,p.model,p.sku,p.region,p.wifi_class,p.bands,p.notes))
        except Exception:
            raise HTTPException(409, "SKU and region already exist")
        return {"id":cur.lastrowid,"status":"created"}

@app.get("/api/listings")
def listings(product_id: int | None = None):
    with connect() as c:
        q = """SELECT l.*,p.brand,p.model,p.sku,p.region FROM listings l
               JOIN products p ON p.id=l.product_id"""
        rows = c.execute(q + (" WHERE p.id=?" if product_id else "") + " ORDER BY p.brand,l.channel",
                         ((product_id,) if product_id else ())).fetchall()
        return [dict(r) for r in rows]

@app.post("/api/products/{product_id}/listings")
def add_listing(product_id: int, item: ListingIn):
    if item.channel not in ("amazon","brand_official"):
        raise HTTPException(400,"channel must be amazon or brand_official")
    with connect() as c:
        try:
            cur = c.execute("""INSERT INTO listings
                (product_id,channel,currency,url,price_selector,enabled,notes)
                VALUES (?,?,?,?,?,?,?)""",
                (product_id,item.channel,item.currency,str(item.url) if item.url else None,
                 item.price_selector,int(item.enabled),item.notes))
        except Exception:
            raise HTTPException(409,"listing already exists or product not found")
        return {"id":cur.lastrowid,"status":"created"}

@app.get("/api/prices")
def prices(product_id: int | None = None, listing_id: int | None = None, limit: int = 100):
    if product_id is None and listing_id is None:
        raise HTTPException(400,"provide product_id or listing_id")
    with connect() as c:
        if listing_id is not None:
            rows = c.execute("""SELECT s.*,l.channel,p.brand,p.model FROM price_snapshots s
                JOIN listings l ON l.id=s.listing_id JOIN products p ON p.id=l.product_id
                WHERE l.id=? ORDER BY s.collected_at DESC LIMIT ?""",(listing_id,min(limit,500))).fetchall()
        else:
            rows = c.execute("""SELECT s.*,l.channel,p.brand,p.model FROM price_snapshots s
                JOIN listings l ON l.id=s.listing_id JOIN products p ON p.id=l.product_id
                WHERE p.id=? ORDER BY s.collected_at DESC LIMIT ?""",(product_id,min(limit,500))).fetchall()
        return [dict(r) for r in rows]

@app.post("/api/listings/{listing_id}/manual-price")
def manual_price(listing_id: int, item: ManualPriceIn):
    with connect() as c:
        exists = c.execute("SELECT id FROM listings WHERE id=?",(listing_id,)).fetchone()
        if not exists:
            raise HTTPException(404,"listing not found")
        c.execute("""INSERT INTO price_snapshots
            (listing_id,price,currency,price_type,status,source_url,confidence,note)
            VALUES (?,?,?,?,?,?,?,?)""",
            (listing_id,item.price,item.currency,item.price_type,"ok",
             str(item.source_url) if item.source_url else None,item.confidence,item.note))
        return {"status":"recorded"}

@app.post("/api/collect")
def collect():
    return {"results":run_collection()}
