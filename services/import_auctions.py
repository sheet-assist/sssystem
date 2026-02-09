import csv
from datetime import datetime
from scrapper.models import MiamiAuction

from django.db import transaction

def import_miami_auctions_from_csv(csv_path):
    inserted = 0
    updated = 0

    with open(csv_path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            auction_id = row["Auction ID"].strip()

            auction_date = datetime.strptime(
                row["Auction Date"], "%m/%d/%Y"
            ).date()

            # -----------------------------
            # Build defaults dynamically
            # -----------------------------
            defaults = {
                "auction_status" : row["Status"],
                "county" : row["county"],
                "state" : row["state"],
                "auction_date": auction_date,
                "auction_type": row["Auction Type"],
                "case_number": row["Case #"],
                "final_judgment_amount": row["Final Judgment Amount"],
                "parcel_id": row["Parcel ID"],
                "property_address": row["Property Address"],
                "city_state_zip": row["City/State/Zip"],
                "assessed_value": row["Assessed Value"],
                "plaintiff_max_bid": row["Plaintiff Max Bid"],
                "auction_url" :row["auction_url"]
            }

            # ✅ Only update start_time if CSV has a value
            start_time = row.get("Start Time", "").strip()
            if start_time:
                defaults["start_time"] = start_time

            obj, created = MiamiAuction.objects.update_or_create(
                auction_id=auction_id,
                defaults=defaults
            )

            if created:
                inserted += 1
            else:
                updated += 1

    return {
        "inserted": inserted,
        "updated": updated
    }
