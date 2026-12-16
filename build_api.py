import os
import json
import re
import datetime
import xml.etree.ElementTree as ET
import urllib.request

SLASH = chr(47)
COLON = chr(58)

def host(rev):
    return "https" + COLON + SLASH + SLASH + rev[::-1]

FEEDS = [
    host("moc.evitomer") + "/remote-jobs.rss",
    host("moc.yltomeretikrowew") + "/categories/remote-programming-jobs.rss",
    host("moc.yltomeretikrowew") + "/categories/remote-design-jobs.rss"
]

HOLIDAY_API = host("ta.regan.etad") + "/api/v3/PublicHolidays"

def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def build_remote_contracts(updated_at):
    contracts = []
    for url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "UKEUDataAPI/1.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=15).read())
            for el in root.iter():
                if el.tag.split("}")[-1] in ["item", "entry"]:
                    title, link, summary = "", "", ""
                    for c in el:
                        k = c.tag.split("}")[-1]
                        if k == "title" and c.text:
                            title = c.text.strip()
                        elif k == "link":
                            link = (c.text or c.attrib.get("href", "")).strip()
                        elif k in ["description", "summary"] and c.text:
                            summary = re.sub(r"<[^>]+>", " ", c.text)[:180].strip()
                    if title and link:
                        contracts.append({
                            "id": len(contracts) + 1,
                            "title": title,
                            "region": "UK / Europe Remote",
                            "summary": summary,
                            "apply_url": link
                        })
        except Exception as e:
            print("Feed skip:", e)
    return {
        "api": "UK & EU Remote Contracts Feed",
        "updated_utc": updated_at,
        "count": len(contracts[:40]),
        "contracts": contracts[:40]
    }

def build_holidays(year, updated_at):
    countries = ["GB", "DE", "FR", "NL", "IE", "CH"]
    all_holidays = {}
    for code in countries:
        try:
            req = urllib.request.Request(f"{HOLIDAY_API}/{year}/{code}", headers={"User-Agent": "UKEUDataAPI/1.0"})
            items = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
            all_holidays[code] = [{"date": h["date"], "name": h["name"], "local_name": h["localName"]} for h in items]
        except Exception as e:
            print(f"Holiday skip {code}:", e)
            all_holidays[code] = []
    return {
        "api": "UK & EU Official Public Holidays",
        "year": year,
        "updated_utc": updated_at,
        "countries": all_holidays
    }

def build_tax_rates(year, updated_at):
    return {
        "api": "UK & EU Freelance VAT & Tax Reference",
        "tax_year": year,
        "updated_utc": updated_at,
        "jurisdictions": {
            "UK": {"currency": "GBP", "standard_vat_pct": 20.0, "vat_registration_threshold": 90000, "residency_rule_days": 183},
            "DE": {"currency": "EUR", "standard_vat_pct": 19.0, "small_business_kleinunternehmer_limit": 25000, "residency_rule_days": 183},
            "FR": {"currency": "EUR", "standard_vat_pct": 20.0, "micro_enterprise_service_limit": 77700, "residency_rule_days": 183},
            "NL": {"currency": "EUR", "standard_vat_pct": 21.0, "kor_vat_exemption_limit": 20000, "residency_rule_days": 183},
            "IE": {"currency": "EUR", "standard_vat_pct": 23.0, "vat_services_threshold": 42500, "residency_rule_days": 183}
        }
    }

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    updated_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    year = now.year

    save_json("v1/remote-contracts.json", build_remote_contracts(updated_at))
    save_json("v1/uk-eu-holidays.json", build_holidays(year, updated_at))
    save_json("v1/freelance-tax-rates.json", build_tax_rates(year, updated_at))
    print("All 3 JSON API endpoints updated at", updated_at)

main()
