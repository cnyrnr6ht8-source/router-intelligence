"""Amazon UK price lookup via the official Creators API.

No HTML scraping is performed. Credentials must be supplied as GitHub Actions
secrets; never commit credentials or affiliate tags to the repository.
"""
import json
import os
import urllib.parse
import urllib.request
from urllib.error import HTTPError, URLError

TOKEN_URL = "https://api.amazon.co.uk/auth/o2/token"
API_URL = "https://creatorsapi.amazon/catalog/v1/searchItems"
MARKETPLACE = "www.amazon.co.uk"

def _post_json(url, payload, headers):
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def search_router(product):
    client_id = os.getenv("AMAZON_CREATORS_CLIENT_ID", "").strip()
    client_secret = os.getenv("AMAZON_CREATORS_CLIENT_SECRET", "").strip()
    partner_tag = os.getenv("AMAZON_UK_PARTNER_TAG", "").strip()
    if not all((client_id, client_secret, partner_tag)):
        return {"status": "awaiting_credentials",
                "note": "Amazon UK Creators API needs approved Associates access and GitHub Actions secrets."}

    try:
        token_data = _post_json(TOKEN_URL, {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": "creatorsapi::default"
        }, {"Content-Type": "application/json"})
        token = token_data["access_token"]
        keywords = f'{product["brand"]} {product["model"]}'
        result = _post_json(API_URL, {
            "partnerTag": partner_tag,
            "marketplace": MARKETPLACE,
            "keywords": keywords,
            "searchIndex": "Electronics",
            "itemCount": 10,
            "condition": "New",
            "resources": [
                "itemInfo.title",
                "offersV2.listings.price",
                "offersV2.listings.availability",
                "offersV2.listings.condition",
                "offersV2.listings.merchantInfo",
                "offersV2.listings.isBuyBoxWinner"
            ]
        }, {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "x-marketplace": MARKETPLACE
        })
        items = result.get("searchResult", {}).get("items", [])
        model_key = product["sku"].lower().replace("-", "").replace(" ", "")
        candidates = []
        for item in items:
            title = item.get("itemInfo", {}).get("title", {}).get("displayValue", "")
            compact_title = title.lower().replace("-", "").replace(" ", "")
            if model_key not in compact_title:
                continue
            listings = item.get("offersV2", {}).get("listings", [])
            for offer in listings:
                if offer.get("condition", {}).get("value") != "New":
                    continue
                money = offer.get("price", {}).get("money", {})
                amount = money.get("amount")
                if amount is None:
                    continue
                availability = offer.get("availability", {}).get("type", "UNKNOWN")
                merchant = offer.get("merchantInfo", {}).get("name", "Unknown seller")
                candidates.append({
                    "price": float(amount),
                    "currency": money.get("currency", "GBP"),
                    "seller": merchant,
                    "availability": availability,
                    "is_buy_box": bool(offer.get("isBuyBoxWinner")),
                    "title": title,
                    "url": item.get("detailPageURL", ""),
                    "asin": item.get("asin", "")
                })
        if not candidates:
            return {"status": "no_matching_offer",
                    "note": "Creators API returned no exact model match with a new offer."}
        candidates.sort(key=lambda x: (not x["is_buy_box"], x["price"]))
        best = candidates[0]
        return {"status": "ok", **best, "note": "Amazon UK Creators API"}
    except HTTPError as exc:
        return {"status": "api_error", "note": f"Creators API HTTP {exc.code}; check approval, marketplace tag and credentials."}
    except (URLError, TimeoutError, KeyError, ValueError) as exc:
        return {"status": "api_error", "note": f"Creators API request failed: {type(exc).__name__}"}
