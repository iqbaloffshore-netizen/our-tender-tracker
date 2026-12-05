import requests
from bs4 import BeautifulSoup
import os
import datetime
import logging
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Wootz Solutions ke liye targeted keywords
KEYWORDS = [
    "steel", "structural", "fabrication", "industrial", "pipe", "plate",
    "girder", "bridge", "railway", "refinery", "RDSS", "substation",
    "tower", "electrical", "mechanical", "maintenance"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

def send_telegram(msg: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        logging.error("Telegram credentials missing")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        logging.error(f"Telegram error: {e}")

def scrape_gem_bids():
    """Direct scraping of bidplus.gem.gov.in - India's official tender portal"""
    all_bids = []
    
    # First 3 pages of active bids (covers last 24-48 hours)
    for page in range(1, 4):
        url = f"https://bidplus.gem.gov.in/bidlists?bidlists&page_no={page}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                logging.warning(f"GeM page {page} returned {resp.status_code}")
                continue
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Find all bid items
            bid_items = soup.find_all('div', class_='bid_no')
            
            for item in bid_items:
                # Extract bid number
                bid_no = item.get_text(strip=True)
                
                # Find parent container for more details
                parent = item.parent
                
                # Extract title
                title_elem = parent.find('p', class_='bid_name')
                title = title_elem.get_text(strip=True) if title_elem else "No title"
                
                # Extract organization
                org_elem = parent.find('p', class_='org_name')
                org = org_elem.get_text(strip=True) if org_elem else "Unknown"
                
                # Extract end date
                date_elem = parent.find('p', class_='bid_end_date')
                end_date = date_elem.get_text(strip=True) if date_elem else "N/A"
                
                # Check if matches our keywords
                text_to_check = f"{title} {org}".lower()
                if any(kw.lower() in text_to_check for kw in KEYWORDS):
                    all_bids.append({
                        "bid_no": bid_no,
                        "title": title,
                        "org": org,
                        "end_date": end_date,
                        "url": f"https://bidplus.gem.gov.in/bidding/bid/getBidResultView/{bid_no.split('/')[-1]}" if '/' in bid_no else "#"
                    })
            
            time.sleep(2)  # Be polite to the server
            
        except Exception as e:
            logging.error(f"Error scraping GeM page {page}: {e}")
            continue
    
    return all_bids

def main():
    logging.info("Wootz Tender Tracker - GeM Direct Scraper started...")
    date_str = datetime.datetime.now().strftime("%d %B %Y, %I:%M %p")
    
    msg = f"<b>🏗️ Wootz Solutions - Tender Alert</b>\n"
    msg += f"📅 {date_str}\n\n"
    
    bids = scrape_gem_bids()
    
    if bids:
        msg += f"<b>✅ Found {len(bids)} relevant tenders:</b>\n\n"
        for i, bid in enumerate(bids[:10], 1):  # Top 10 only
            msg += f"<b>{i}. {bid['bid_no']}</b>\n"
            msg += f"📌 {bid['title']}\n"
            msg += f"🏢 {bid['org']}\n"
            msg += f"⏰ End: {bid['end_date']}\n"
            msg += f"🔗 View: https://bidplus.gem.gov.in/bidlists\n\n"
    else:
        msg += "ℹ️ No matching tenders found in last 48 hours.\n"
        msg += "Keywords checked: steel, structural, fabrication, industrial, pipe, plate, girder, bridge, railway, refinery, RDSS, substation, tower, electrical, mechanical, maintenance"
    
    send_telegram(msg)
    logging.info(f"Scan complete. Found {len(bids)} matching tenders.")

if __name__ == "__main__":
    main()
