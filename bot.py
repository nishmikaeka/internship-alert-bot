import sqlite3
import logging
import requests
import time
import sys
import io
import random
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import os
from dotenv import load_dotenv

load_dotenv() 


# ─── SYSTEM ENCODING FIX ─────────────────────────────────────────────────────
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


# ─── CONFIGURATION ───────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")

SEARCH_KEYWORDS = [
    # Original keywords
    "backend developer intern",
    "backend engineer intern",
    "full stack developer intern",
    "fullstack developer intern",
    "software engineer intern",
    "frontend developer intern",
    "intern software engineer",
    "intern backend developer",
    "fullstack developer internship",
    "software engineer internship",
    "backend engineer internship",
    "backend developer internship",

    # ── NEW: "Intern - X" style titles (word-order variants) ──
    "intern software engineering",
    "intern backend engineering",
    "intern full stack",
    "intern fullstack",
    "intern frontend",
    "intern web developer",
    "intern developer",

    # ── NEW: broader engineering intern catches ──
    "software engineering intern",
    "engineering intern",
    "web developer intern",
    "web development intern",
    "junior software engineer",
    "entry level software engineer",
    "entry level developer",

]

LOCATIONS = ["Sri Lanka", "remote", "worldwide"]
DB_PATH   = "seen_jobs.db"

# ─── LOGGING ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ─── DATABASE ────────────────────────────────────────────────────────────────

def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute(
        """CREATE TABLE IF NOT EXISTS seen_jobs (
               id      TEXT PRIMARY KEY,
               title   TEXT,
               seen_at TEXT
           )"""
    )
    con.commit()
    con.close()


def is_new(job_id: str) -> bool:
    con = sqlite3.connect(DB_PATH)
    row = con.execute("SELECT 1 FROM seen_jobs WHERE id=?", (job_id,)).fetchone()
    con.close()
    return row is None


def mark_seen(job_id: str, title: str):
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "INSERT OR IGNORE INTO seen_jobs VALUES (?,?,?)",
        (job_id, title, datetime.now(timezone.utc).isoformat()),
    )
    con.commit()
    con.close()

# ─── TELEGRAM ────────────────────────────────────────────────────────────────

def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id":                  TELEGRAM_CHAT_ID,
        "text":                     message,
        "parse_mode":               "HTML",
        "disable_web_page_preview": False,
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
    except Exception as e:
        log.error(f"Telegram error: {e}")


def format_job(title, company, location, link):
    return (
        f"🔔 <b>New Internship Found!</b>\n\n"
        f"📌 <b>{title}</b>\n"
        f"🏢 {company}\n"
        f"📍 {location}\n"
        f"🔗 <a href='{link}'>Apply here</a>\n"
        f"📰 Source: LinkedIn"
    )

# ─── SCRAPER: LinkedIn ────────────────────────────────────────────────────────

def scrape_linkedin(keyword: str, location: str) -> list[dict]:
    """
    Uses LinkedIn's public guest jobs API (no login required).
    f_TPR=r86400 filters for jobs posted in the last 24 hours.
    """
    jobs      = []
    is_remote = location.lower() in ("remote", "worldwide")

    params = {
        "keywords": (keyword + " remote") if is_remote else keyword,
        "location": "" if is_remote else "Sri Lanka",
        "geoId":    "" if is_remote else "221",   # 221 = Sri Lanka
        "f_TPR":    "r86400",                     # last 24 hours
        "start":    "0",
    }

    base = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
    try:
        r    = requests.get(base, params=params, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")

        for card in soup.find_all("li"):
            title_tag = card.find("h3")
            link_tag  = card.find("a")
            if not title_tag or not link_tag:
                continue

            link    = link_tag.get("href", "").split("?")[0]
            loc_tag = card.find("span", class_="job-search-card__location")

            jobs.append({
                "id":       link,
                "title":    title_tag.get_text(strip=True),
                "company":  card.find("h4").get_text(strip=True) if card.find("h4") else "Unknown",
                "location": loc_tag.get_text(strip=True) if loc_tag else location,
                "link":     link,
            })

    except Exception as e:
        log.error(f"LinkedIn scrape error [{keyword} / {location}]: {e}")

    log.info(f"LinkedIn [{keyword} / {location}]: {len(jobs)} listings found")
    return jobs

# ─── FILTERS ─────────────────────────────────────────────────────────────────

MUST_HAVE = ["intern", "internship", "trainee", "graduate", "entry", "junior"]

# ─── COMPANY BLACKLIST ───────────────────────────────────────────────────────
# Add company names here (case-insensitive) to stop receiving their alerts.
# Partial matches work — e.g. "zenithbyte" will block "Zenithbyte Pvt Ltd" too.
BLACKLISTED_COMPANIES = [
    "zenithbyte",
    "infrabyte consulting",
    "skillzenloop",
    "dexter's tech",
    "dexters tech",
    "webs it solution",
    "fetchjobs.co",
    "argo intern",
    "qskill",
    "craticai",
    "wake up whistle",
    "acrotinel",
    "iart technologies",
    "vrutsa solutions",
    "krafzen",
    "fireblaze ai school",
    "ai startup impact",
    "web boost solutions by um",
]

def is_relevant(title: str) -> bool:
    t = title.lower()
    return any(w in t for w in MUST_HAVE)

def is_blacklisted(company: str) -> bool:
    c = company.lower().strip()
    return any(b in c for b in BLACKLISTED_COMPANIES)

# ─── CORE LOOP ───────────────────────────────────────────────────────────────

def run_check():
    log.info("─── Starting job check (last 24h) ───")
    new_count = 0

    for keyword in SEARCH_KEYWORDS:
        for location in LOCATIONS:
            for job in scrape_linkedin(keyword, location):
                if not is_relevant(job["title"]):
                    continue
                if is_blacklisted(job["company"]):
                    log.info(f"Skipped (blacklisted): {job['company']} — {job['title']}")
                    continue
                if is_new(job["id"]):
                    mark_seen(job["id"], job["title"])
                    send_telegram(format_job(
                        job["title"],
                        job["company"],
                        job["location"],
                        job["link"],
                    ))
                    new_count += 1
                    time.sleep(random.uniform(1.0, 3.0))  # avoid Telegram rate limit

            # Small delay between LinkedIn requests to avoid rate limiting
            time.sleep(random.uniform(2.0, 4.0))

    log.info(f"Check finished. {new_count} new alert(s) sent.")

# ─── ENTRY POINT ─────────────────────────────────────────────────────────────

def main():
    init_db()
    log.info("Bot is active...")
    send_telegram(
        "🤖 <b>Internship Bot Started!</b>\n\n"
        "📡 Source: <b>LinkedIn</b>\n"
        "🕐 Checking every ~1 hour\n"
        "🗓 Filter: jobs posted in the last 24 hours\n"
        "📍 Locations: Sri Lanka + Remote + Worldwide"
    )

    while True:
        run_check()
        sleep_seconds = random.randint(3000, 4200)  # 50–70 min jitter
        log.info(f"Sleeping {sleep_seconds // 60} min until next check...")
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    main()