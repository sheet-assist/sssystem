import re
import pandas as pd
import os
from datetime import date, timedelta
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

print("🔥 Script started")

CSV_FILE = "miami_auctions.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}

LABEL_REGEX_MAP = {
    r"auction\s*type": "Auction Type",
    r"case\s*#|case\s*number": "Case #",
    r"final\s*judgment": "Final Judgment Amount",
    r"parcel\s*id": "Parcel ID",
    r"property\s*address": "Property Address",
    r"assessed\s*value": "Assessed Value",
    r"plaintiff\s*max\s*bid|opening\s*bid": "Opening Bid",
}

# ---------------- HELPERS ----------------

def money_to_float(val):
    if not val:
        return 0.0
    val = re.sub(r"[^\d.]", "", val)
    return float(val) if val else 0.0

def is_third_party(sold_to):
    return sold_to.strip().lower() == "3rd party bidder"

# ---------------- CORE SCRAPER ----------------

def rundates(page, auction_date, base_url, state, county):
    print(f"📅 Processing {auction_date}")

    url = (
        f"{base_url}/index.cfm"
        f"?zaction=AUCTION&Zmethod=PREVIEW&AUCTIONDATE={auction_date}"
    )

    try:
        page.goto(url, timeout=30000)
        page.wait_for_selector(".AUCTION_ITEM", timeout=20000)
    except PlaywrightTimeoutError:
        print(f"⚠ No auctions found / blocked for {auction_date}")
        return

    soup = BeautifulSoup(page.content(), "html.parser")
    auctions = soup.select(".AUCTION_ITEM")

    rows = []

    for a in auctions:
        auction_id = a.get("aid", "")

        start_time = (
            a.select_one(".ASTAT_MSGB").get_text(strip=True)
            if a.select_one(".ASTAT_MSGB")
            else ""
        )

        status = ""
        if "Canceled" in start_time:
            status = start_time
            start_time = ""

        record = {
            "state": state,
            "county": county,
            "Auction Date": auction_date,
            "Auction ID": auction_id,
            "Start Time": start_time,
            "Auction Type": "",
            "Case #": "",
            "Final Judgment Amount": "",
            "Opening Bid": "",
            "Parcel ID": "",
            "Property Address": "",
            "City/State/Zip": "",
            "Assessed Value": "",
            "Status": status,
            "Sold Amount": "",
            "Sold To": "",
            "auction_url": url
        }

        # -------- AUCTION DETAILS --------
        for row in a.select(".AUCTION_DETAILS table.ad_tab tr"):
            tds = row.select("td")
            if len(tds) < 2:
                continue

            raw_label = tds[0].get_text(" ", strip=True).lower()
            value = tds[1].get_text(" ", strip=True)

            if raw_label == "":
                record["City/State/Zip"] = value
                continue

            for pattern, field in LABEL_REGEX_MAP.items():
                if re.search(pattern, raw_label, re.IGNORECASE):
                    record[field] = value
                    break

        # -------- SOLD DETAILS --------
        auction_stats = a.select_one(".AUCTION_STATS")
        if not status and auction_stats:
            record["Status"] = "Sold"

            sold_amount_el = auction_stats.select_one(".ASTAT_MSGD")
            sold_to_el = auction_stats.select_one(".ASTAT_MSG_SOLDTO_MSG")

            if sold_amount_el:
                record["Sold Amount"] = sold_amount_el.get_text(strip=True)
            if sold_to_el:
                record["Sold To"] = sold_to_el.get_text(strip=True)

        # ---------------- FILTER LOGIC (CORRECT) ----------------

        auction_type = record["Auction Type"].lower()
        sold_amt = money_to_float(record["Sold Amount"])
        final_judgment = money_to_float(record["Final Judgment Amount"])
        opening_bid = money_to_float(record["Opening Bid"])
        sold_to = record["Sold To"]

        qualifies = False

        if record["Status"] == "Sold" and is_third_party(sold_to):

            # ✅ FORECLOSURE RULE
            if "foreclosure" in auction_type:
                if sold_amt >= final_judgment + 10000:
                    qualifies = True

            # ✅ TAXDEED RULE (IMPORTANT FIX)
            elif "tax" in auction_type:
                if sold_amt <= opening_bid - 10000:
                    qualifies = True

        if qualifies:
            rows.append(record)
        else:
            # Optional debug visibility
            pass

    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(
            CSV_FILE,
            mode="a",
            index=False,
            header=not os.path.exists(CSV_FILE)
        )

    print(f"✅ {len(rows)} qualifying records saved for {auction_date}")

# ---------------- RUNNER ----------------

def run_auctions(start_date, end_date, base_url, state, county):
    print("🚀 Starting browser")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            slow_mo=100,
            args=["--disable-blink-features=AutomationControlled"]
        )

        context = browser.new_context(
            user_agent=HEADERS["User-Agent"],
            extra_http_headers=HEADERS,
            viewport={"width": 1280, "height": 800}
        )

        page = context.new_page()
        page.goto("https://example.com")

        current_date = start_date
        while current_date < end_date:
            rundates(
                page,
                current_date.strftime("%m/%d/%Y"),
                base_url, state, county
            )
            current_date += timedelta(days=1)

        page.wait_for_timeout(3000)
        browser.close()

# ---------------- ENTRY POINT ----------------

if __name__ == "__main__":
    run_auctions(
        start_date=date(2025, 12, 1),
        end_date=date(2025, 12, 9),
        base_url="https://www.miamidade.realforeclose.com",
        state="FL",
        county="Miami-Dade"
    )
