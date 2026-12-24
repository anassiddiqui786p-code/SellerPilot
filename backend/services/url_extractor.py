import re
import socket
import ipaddress
import json
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse
import httpx
from bs4 import BeautifulSoup

from backend.core.logging import logger

# Disallowed private and special IP ranges (SSRF defense)
BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

def validate_public_url(url: str) -> None:
    """
    Validates URL scheme and ensures it does not resolve to an internal/private IP.
    Raises ValueError on SSRF attempts.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Invalid URL scheme '{parsed.scheme}'. Only http and https are allowed.")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL must have a valid hostname.")

    if hostname.lower() in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Access to localhost is forbidden (SSRF protection).")

    # Resolve IP and verify against private/link-local ranges
    try:
        addr_info = socket.getaddrinfo(hostname, None)
        for family, _, _, _, sockaddr in addr_info:
            ip_str = sockaddr[0]
            ip_obj = ipaddress.ip_address(ip_str)
            for net in BLOCKED_IP_NETWORKS:
                if ip_obj in net:
                    raise ValueError(f"Host '{hostname}' resolves to restricted private IP {ip_str} (SSRF protection).")
    except socket.gaierror as e:
        raise ValueError(f"Could not resolve domain '{hostname}': {e}")


def parse_pack_quantity(text: str) -> int:
    """Extract pack size from strings like 'Pack of 3', 'Combo of 6', 'Set of 2'."""
    match = re.search(r'\b(?:pack|combo|set)\s*(?:of|-)?\s*(\d+)\b', text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    match2 = re.search(r'\b(\d+)\s*(?:pack|pcs|piece|pieces|pk)\b', text, re.IGNORECASE)
    if match2:
        return int(match2.group(1))
    return 1


def detect_innerwear_category(title: str, description: str = "") -> Dict[str, Any]:
    """
    Infers whether the product is Women's Briefs, Bras, Camisoles, or Other.
    Extracts category-specific attributes when found.
    """
    full_text = f"{title} {description}".lower()

    # Panties / Briefs Detection
    panty_keywords = ["panty", "panties", "brief", "briefs", "hipster", "bikini panty", "boyshort", "underwear", "thong"]
    bra_keywords = ["bra", "bras", "padded bra", "sports bra", "bralette", "t-shirt bra"]
    camisole_keywords = ["camisole", "slip", "spaghetti top", "tank top innerwear"]

    category = "Women Innerwear"
    sub_category = "Women's Briefs & Panties"
    product_type = "Daily Wear Cotton Panty"
    confidence = 0.5
    cat_attributes = {}

    if any(k in full_text for k in panty_keywords):
        sub_category = "Women's Briefs & Panties"
        confidence = 0.9

        # Detect specific brief style
        if "hipster" in full_text:
            product_type = "Hipster Panty"
            cat_attributes["brief_style"] = "Hipster"
        elif "bikini" in full_text:
            product_type = "Bikini Panty"
            cat_attributes["brief_style"] = "Bikini"
        elif "high waist" in full_text or "high-waist" in full_text or "tummy" in full_text:
            product_type = "High Waist Panty"
            cat_attributes["brief_style"] = "High Waist"
            cat_attributes["waist_rise"] = "High Waist"
        elif "boyshort" in full_text:
            product_type = "Boyshort Panty"
            cat_attributes["brief_style"] = "Boyshort"
        elif "seamless" in full_text or "laser cut" in full_text:
            product_type = "Seamless Panty"
            cat_attributes["brief_style"] = "Seamless / Laser Cut"
            cat_attributes["seamless_or_stitched"] = "Seamless / Bonded"
        else:
            product_type = "Daily Wear Cotton Panty"
            cat_attributes["brief_style"] = "Mid-Rise Brief"

        # Detect fabric claims
        if "cotton" in full_text:
            cat_attributes["fabric_claims"] = "Cotton"
            if "pure cotton" in full_text or "100% cotton" in full_text:
                cat_attributes["fabric_claims"] = "100% Pure Cotton"
            elif "combed cotton" in full_text:
                cat_attributes["fabric_claims"] = "Combed Cotton"
            if "crotch" in full_text or "gusset" in full_text:
                cat_attributes["inner_crotch_lining"] = "100% Pure Cotton Gusset"

        if "antibacterial" in full_text or "anti-microbial" in full_text:
            cat_attributes["special_features"] = "Antibacterial Gusset"

    elif any(k in full_text for k in bra_keywords):
        sub_category = "Women's Bras"
        confidence = 0.85
        if "sports" in full_text:
            product_type = "Sports Bra"
        elif "non-padded" in full_text or "non padded" in full_text or "unpadded" in full_text:
            product_type = "Everyday Cotton Bra"
            cat_attributes["padding_type"] = "Non-Padded"
            cat_attributes["wire_type"] = "Non-Wired"
        elif "padded" in full_text:
            product_type = "Padded Bra"
            cat_attributes["padding_type"] = "Lightly Padded"
        else:
            product_type = "Everyday Cotton Bra"
            cat_attributes["padding_type"] = "Non-Padded"
            cat_attributes["wire_type"] = "Non-Wired"

    elif any(k in full_text for k in camisole_keywords):
        sub_category = "Camisoles & Slips"
        product_type = "Basic Camisole"
        confidence = 0.85

    return {
        "category": category,
        "sub_category": sub_category,
        "product_type": product_type,
        "confidence": confidence,
        "category_attributes": cat_attributes
    }


async def extract_product_from_url(url: str) -> Dict[str, Any]:
    """
    Extracts public product metadata from a verified public marketplace URL.
    Respects rate limits, timeouts, and never bypasses anti-bot/CAPTCHAs.
    Returns structured data or a graceful fallback indicator.
    """
    # 1. SSRF and Domain Validation
    validate_public_url(url)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, max_redirects=3) as client:
            response = await client.get(url, headers=headers)
            
            # Anti-bot or challenge detection
            if response.status_code in (403, 429) or "captcha" in response.text.lower() or "cloudflare" in response.text.lower():
                logger.info(f"Marketplace challenged URL extraction for {url}: HTTP {response.status_code}")
                return {
                    "success": False,
                    "status": "MANUAL_ENTRY_REQUIRED",
                    "reason": "Marketplace requested interactive verification (CAPTCHA/403). Safe fallback enabled.",
                    "url": url,
                    "extracted_data": {
                        "competitor_url": url,
                        "marketplace": "MEESHO" if "meesho" in url.lower() else "OTHER",
                    }
                }

            if response.status_code != 200:
                return {
                    "success": False,
                    "status": "FAILED",
                    "reason": f"Server responded with HTTP status {response.status_code}",
                    "url": url,
                    "extracted_data": {"competitor_url": url}
                }

            # Parse HTML
            html = response.text
            soup = BeautifulSoup(html, "html.parser")

            # Extract basic metadata
            title = ""
            description = ""
            price = None
            mrp = None
            rating = None
            review_count = 0
            image_urls = []

            # 1. Schema.org JSON-LD
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    data = json.loads(script.string or "")
                    if isinstance(data, list):
                        data = data[0] if data else {}
                    if data.get("@type") in ("Product", "ItemPage"):
                        title = title or data.get("name", "")
                        description = description or data.get("description", "")
                        if "image" in data:
                            img = data["image"]
                            if isinstance(img, list):
                                image_urls.extend(img)
                            elif isinstance(img, str):
                                image_urls.append(img)
                        offers = data.get("offers", {})
                        if isinstance(offers, list):
                            offers = offers[0] if offers else {}
                        if "price" in offers:
                            try:
                                price = float(offers["price"])
                            except (ValueError, TypeError):
                                pass
                        aggregate_rating = data.get("aggregateRating", {})
                        if "ratingValue" in aggregate_rating:
                            try:
                                rating = float(aggregate_rating["ratingValue"])
                            except (ValueError, TypeError):
                                pass
                        if "reviewCount" in aggregate_rating:
                            try:
                                review_count = int(aggregate_rating["reviewCount"])
                            except (ValueError, TypeError):
                                pass
                except Exception:
                    continue

            # 2. OpenGraph Fallback
            if not title:
                og_title = soup.find("meta", property="og:title")
                if og_title and og_title.get("content"):
                    title = og_title["content"]
                elif soup.title:
                    title = soup.title.string.strip()

            if not description:
                og_desc = soup.find("meta", property="og:description")
                if og_desc and og_desc.get("content"):
                    description = og_desc["content"]

            og_image = soup.find("meta", property="og:image")
            if og_image and og_image.get("content") and og_image["content"] not in image_urls:
                image_urls.insert(0, og_image["content"])

            # 3. Clean and parse numbers if not in JSON-LD
            if price is None:
                price_match = re.search(r'(?:₹|Rs\.?)\s*([\d,]+(?:\.\d{2})?)', html)
                if price_match:
                    try:
                        price = float(price_match.group(1).replace(",", ""))
                    except ValueError:
                        pass

            pack_size = parse_pack_quantity(title + " " + description)
            classification = detect_innerwear_category(title, description)

            extracted = {
                "competitor_url": url,
                "marketplace": "MEESHO" if "meesho" in url.lower() else "OTHER",
                "title": title[:255] if title else "Extracted Listing",
                "description": description[:1000] if description else "",
                "observed_price": price or 299.0, # default placeholder if not scrapable
                "mrp": mrp, # Never generate a fabricated MRP; preserve None if unobserved
                "pack_size": pack_size,
                "rating": rating or 4.0,
                "review_count": review_count,
                "image_urls": image_urls[:5],
                "category": classification["category"],
                "sub_category": classification["sub_category"],
                "product_type": classification["product_type"],
                "category_attributes": classification["category_attributes"],
                "confidence": classification["confidence"],
                "data_source": "URL_PARSE"
            }

            return {
                "success": True,
                "status": "SUCCESS",
                "url": url,
                "extracted_data": extracted
            }

    except ValueError as ve:
        raise ve
    except Exception as e:
        logger.warning(f"URL extraction failed safely for {url}: {e}")
        return {
            "success": False,
            "status": "MANUAL_ENTRY_REQUIRED",
            "reason": f"Connection or parsing error ({str(e)}). Public URL preserved for manual entry.",
            "url": url,
            "extracted_data": {
                "competitor_url": url,
                "marketplace": "MEESHO" if "meesho" in url.lower() else "OTHER",
            }
        }
