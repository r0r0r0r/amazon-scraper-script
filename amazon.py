import os
import requests
import json
from typing import List, Dict

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------
# Set your ScraperAPI key as an environment variable for security
SCRAPERAPI_KEY = os.getenv("SCRAPERAPI_KEY")
if not SCRAPERAPI_KEY:
    raise EnvironmentError("Please set the SCRAPERAPI_KEY environment variable.")

SCRAPERAPI_ENDPOINT = "https://api.scraperapi.com/structured/amazon/search"

# ------------------------------------------------------------
# Helper Functions
# ------------------------------------------------------------
def fetch_amazon_search_results(keyword: str, domain: str = "amazon.in", max_pages: int = 1) -> List[Dict]:
    """Fetch organic search results from Amazon for a given keyword.

    Parameters
    ----------
    keyword: str
        Search term to query Amazon.
    domain: str, optional
        Amazon regional domain (default: "amazon.in").
    max_pages: int, optional
        Number of pagination pages to fetch (ScraperAPI may support this via `page` param).

    Returns
    -------
    List[Dict]
        A list of product dictionaries as returned by ScraperAPI.
    """
    results = []
    for page in range(1, max_pages + 1):
        params = {
            "api_key": SCRAPERAPI_KEY,
            "query": keyword,
            "amazon_domain": domain,
            "page": page,
        }
        try:
            resp = requests.get(SCRAPERAPI_ENDPOINT, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            organic = data.get("organic_results", [])
            results.extend(organic)
        except Exception as e:
            print(f"[WARN] Failed to fetch page {page}: {e}")
            break
    return results

def filter_low_competition(products: List[Dict], max_reviews: int = 100, max_bsr: int = 50000) -> List[Dict]:
    """Return products with review count below a threshold and BSR below a threshold."""
    filtered = []
    for product in products:
        reviews = int(product.get("reviews", 0) or 0)
        # Assuming BSR is provided in a 'best_sellers_rank' field if available
        bsr = int(product.get("best_sellers_rank", 0) or 0)
        
        if reviews < max_reviews and (bsr == 0 or bsr < max_bsr):
            filtered.append({
                "title": product.get("title"),
                "reviews": reviews,
                "rating": float(product.get("rating", 0) or 0),
                "price": product.get("price"),
                "asin": product.get("asin"),
                "url": product.get("url"),
                "bsr": bsr
            })
    return filtered

def calculate_opportunity_score(product: Dict, estimated_monthly_sales: float = None) -> float:
    """Calculate an opportunity score.

    The formula from the brief is:
        Opportunity Score = Estimated Monthly Sales Volume / Average Review Count of Top 5 Competitors
    Since we only have a single product's review count, we approximate the denominator
    with its own review count (or a small constant to avoid division by zero).
    """
    reviews = product.get("reviews", 0) or 1  # avoid zero
    if estimated_monthly_sales is None:
        # Placeholder – real sales data would be pulled from Keepa/JungleScout APIs.
        estimated_monthly_sales = 0
    return estimated_monthly_sales / reviews

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Amazon high‑demand low‑competition opportunity finder")
    parser.add_argument("keyword", help="Search keyword (e.g., 'acrylic fridge organizer')")
    parser.add_argument("--domain", default="amazon.in", help="Amazon regional domain (default: amazon.in)")
    parser.add_argument("--max-reviews", type=int, default=100, help="Maximum review count to consider low competition (default: 100)")
    parser.add_argument("--max-bsr", type=int, default=50000, help="Maximum BSR to consider high demand (lower BSR = higher demand) (default: 50000)")
    parser.add_argument("--pages", type=int, default=1, help="Number of result pages to crawl (default: 1)")
    args = parser.parse_args()

    raw_products = fetch_amazon_search_results(args.keyword, args.domain, args.pages)
    low_competition = filter_low_competition(raw_products, args.max_reviews, args.max_bsr)

    print(f"Found {len(low_competition)} low‑competition products for '{args.keyword}'.")
    for prod in low_competition:
        # In a real implementation, you would call Keepa/JungleScout here to get sales volume.
        # For now we set a dummy sales value of 0.
        score = calculate_opportunity_score(prod)
        print("-" * 40)
        print(f"Title : {prod['title']}")
        print(f"ASIN  : {prod.get('asin')}")
        print(f"Reviews: {prod['reviews']}, Rating: {prod['rating']}, Price: {prod['price']}")
        print(f"Opportunity Score (placeholder sales): {score:.2f}")
        print(f"URL   : {prod.get('url')}")

if __name__ == "__main__":
    main()
