import requests
from bs4 import BeautifulSoup
import os
import time
import json

BASE_URL = "https://commandonetworks.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# All products and their pages to scrape
PRODUCTS = {
    "switches": [
        "C3500", "C3000", "E3000", "E1300",
        "C2000", "E2000", "E300", "E200",
        "E100", "SF-SG", "E1100"
    ],
    "routers": [
        "CR2000", "CR1000"
    ],
    "wireless": [
        "WA3000", "WA2000"
    ]
}

# All section pages for each product
SECTIONS = [
    "datasheet",
    "features-and-benefits",
    "software",
    "hardware",
    "specifications",
    "support-and-warranty",
    "ordering-information"
]

# Where to save scraped data
SAVE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "scraped")


def clean_text(text: str) -> str:
    """Remove extra whitespace and navigation junk"""
    lines = text.split("\n")
    cleaned = []
    
    skip_keywords = [
        "sign in", "sign up", "subscribe", "toggle theme",
        "get quote", "partner login", "contact us", "privacy policy",
        "schedule meeting", "loading...", "© commando",
        "tech support", "warranty", "partner program",
        "partner application", "partner locator", "quick portfolio",
        "don't have an account", "download data sheet",
        "table of content", "product overview\nfeatures",
        "about us", "news", "catalog", "gallery", "downloads",
        "features and benefits\nsoftware", "support and warranty\nordering"
    ]
    
    skip_exact = [
        "Support", "Downloads", "Partners", "Gallery", "Company",
        "Product Overview", "Features and Benefits", "Software",
        "Hardware", "Specifications", "Ordering Information",
        "Support and Warranty", "News", "Catalog", "Warranty"
    ]
    
    for line in lines:
        line = line.strip()
        if len(line) < 10:
            continue
        if line in skip_exact:
            continue
        if any(skip in line.lower() for skip in skip_keywords):
            continue
        cleaned.append(line)
    
    return "\n".join(cleaned)


def scrape_page(url: str) -> str:
    """Scrape text content from a single page"""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Remove script and style tags
        for tag in soup(["script", "style", "nav", "footer", "head"]):
            tag.decompose()
        
        text = soup.get_text(separator="\n")
        return clean_text(text)
    
    except requests.RequestException as e:
        print(f"      ❌ Failed: {e}")
        return ""


def scrape_product(category: str, product: str) -> dict:
    """Scrape all sections of a product page"""
    
    product_data = {
        "product": product,
        "category": category,
        "sections": {}
    }
    
    print(f"\n   📦 Scraping {category}/{product}")
    
    for section in SECTIONS:
        url = f"{BASE_URL}/{category}/{product}/{section}"
        print(f"      🔍 {section}...", end=" ")
        
        text = scrape_page(url)
        
        if text:
            product_data["sections"][section] = {
                "url": url,
                "content": text
            }
            print(f"✅ ({len(text)} chars)")
        else:
            print("⏭️  skipped")
        
        # Be polite to server
        time.sleep(1)
    
    return product_data


def save_product_data(product_data: dict):
    """Save scraped product data as JSON and TXT"""
    
    category = product_data["category"]
    product = product_data["product"]
    
    # Create folder
    folder = os.path.join(SAVE_DIR, category)
    os.makedirs(folder, exist_ok=True)
    
    # Save as JSON (for reference)
    json_path = os.path.join(folder, f"{product}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(product_data, f, indent=2, ensure_ascii=False)
    
    # Save as TXT (for RAG ingestion)
    txt_path = os.path.join(folder, f"{product}.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"Product: {product}\n")
        f.write(f"Category: {category}\n")
        f.write("=" * 60 + "\n\n")
        
        for section, data in product_data["sections"].items():
            f.write(f"\n### {section.upper()} ###\n")
            f.write(f"Source: {data['url']}\n\n")
            f.write(data["content"])
            f.write("\n\n" + "-" * 60 + "\n")
    
    print(f"      💾 Saved: {txt_path}")
    return txt_path


def run_scraper() -> list[str]:
    """Main scraper — scrapes all products"""
    
    print("🚀 Starting Commando Networks Web Scraper...")
    os.makedirs(SAVE_DIR, exist_ok=True)
    
    all_files = []
    
    for category, products in PRODUCTS.items():
        print(f"\n{'='*50}")
        print(f"📂 Category: {category.upper()}")
        print(f"{'='*50}")
        
        for product in products:
            product_data = scrape_product(category, product)
            
            # Only save if we got some content
            if any(product_data["sections"].values()):
                path = save_product_data(product_data)
                all_files.append(path)
            else:
                print(f"      ⚠️  No content found for {product}")
    
    print(f"\n{'='*50}")
    print(f"✅ Scraping Complete!")
    print(f"📁 Files saved: {len(all_files)}")
    print(f"📂 Location: {SAVE_DIR}")
    print(f"{'='*50}")
    
    return all_files


if __name__ == "__main__":
    run_scraper()