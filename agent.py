import re
import os
import csv
import json
import time
import random
import imaplib
import requests
import ollama
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.header import Header

# Load secrets and settings securely from local .env file
load_dotenv()

GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
CV_FILE_PATH = os.getenv("CV_FILE_PATH", "CV.pdf")
EMAIL_LANGUAGE = os.getenv("EMAIL_LANGUAGE", "EN").upper()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")
MAX_COMPANIES_PER_QUERY = int(os.getenv("MAX_COMPANIES_PER_QUERY", "40"))
HEADLESS_MODE = os.getenv("HEADLESS_MODE", "False").lower() == "true"
LOG_FILE = os.getenv("LOG_FILE", "processed_emails.csv")

CANDIDATE_PROFILE = os.getenv(
    "CANDIDATE_PROFILE",
    "B.S. IT - Cybersecurity Track candidate targeting Security Architecture, Infrastructure Security, and Junior Cybersecurity roles (Network Security, Risk Management, NCA ECC)."
)

SEARCH_QUERIES = [
    "Corporate headquarters Riyadh",
    "Holding company Riyadh",
    "شركة مركز الملك عبدالله المالي الرياض",
    "شركة المدينة الرقمية الرياض",
]

IGNORE_DOMAINS = (
    "sentry.io", "wixpress.com", "example.com",
    "w3.org", "schema.org", "googleapis.com", "cloudflare.com"
)
IGNORE_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")


def validate_config():
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        raise ValueError(
            "Missing credentials. Create a local .env file based on .env.example before running."
        )


def load_processed_emails():
    if not os.path.exists(LOG_FILE):
        return set()
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        return {row[0].strip().lower() for row in csv.reader(f) if row}


def save_processed_email(email_addr, company_name):
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([email_addr.lower(), company_name, time.strftime("%Y-%m-%d")])


def extract_emails_and_summary(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    found_emails = set()

    def scrape_page(target_url):
        try:
            r = requests.get(target_url, headers=headers, timeout=10)
            if r.status_code != 200:
                return "", ([], [])
            soup = BeautifulSoup(r.text, "html.parser")

            mailto_emails = []
            for a in soup.find_all("a", href=True):
                if a["href"].lower().startswith("mailto:"):
                    clean = a["href"].split(":", 1)[1].split("?")[0].strip().lower()
                    if "@" in clean:
                        mailto_emails.append(clean)

            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            text = " ".join(soup.get_text(separator=" ").split())
            raw_emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", r.text)
            all_raw = raw_emails + mailto_emails
            valid = [
                e.lower() for e in all_raw
                if not e.lower().endswith(IGNORE_EXTS)
                and not any(d in e.lower() for d in IGNORE_DOMAINS)
            ]
            links = [urljoin(target_url, a["href"]) for a in soup.find_all("a", href=True)]
            return text, (valid, links)
        except Exception:
            return "", ([], [])

    text, (emails, links) = scrape_page(url)
    site_text = text[:1800]
    found_emails.update(emails)

    if not found_emails:
        contact_links = [
            l for l in links
            if any(k in l.lower() for k in ("contact", "about", "career", "jobs", "join", "تواصل", "اتصل", "وظائف"))
        ][:3]
        for cl in contact_links:
            _, (c_emails, _) = scrape_page(cl)
            found_emails.update(c_emails)

    sorted_emails = sorted(
        found_emails,
        key=lambda x: (0 if any(k in x for k in ("hr", "career", "jobs", "recruit", "talent")) else 1)
    )
    return (sorted_emails[0] if sorted_emails else None), site_text


def scrape_directory(query, limit):
    companies = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS_MODE)
        page = browser.new_page(locale="ar-SA")
        page.goto(f"https://www.google.com/maps/search/{query}", timeout=60000)
        time.sleep(5)

        feed = page.locator('div[role="feed"]')
        cards = page.locator("a.hfpxzc")

        last_count = 0
        same_count_tries = 0
        while cards.count() < limit and same_count_tries < 4:
            if feed.count() > 0:
                feed.evaluate("el => el.scrollBy(0, 2500)")
                time.sleep(random.uniform(2.0, 3.5))
            current_count = cards.count()
            if current_count == last_count:
                same_count_tries += 1
            else:
                same_count_tries = 0
                last_count = current_count

        count = min(cards.count(), limit)
        place_links = []
        for i in range(count):
            name = cards.nth(i).get_attribute("aria-label")
            href = cards.nth(i).get_attribute("href")
            if name and href:
                place_links.append((name, href))

        for name, href in place_links:
            try:
                page.goto(href, timeout=25000)
                time.sleep(random.uniform(2.5, 4.5))
                website_btn = page.locator('a[data-item-id="authority"]')
                if website_btn.count() > 0:
                    site_url = website_btn.first.get_attribute("href")
                    if site_url:
                        companies.append({"name": name, "website": site_url})
                        print(f"[+] Found website: {site_url}")
            except Exception:
                continue

        browser.close()
    return companies


def filter_and_generate_draft(company_name, site_summary, lang="EN"):
    lang_instruction = (
        "Write the email in clean, confident professional Arabic."
        if lang == "AR"
        else "Write the email in sharp, confident professional English."
    )

    prompt = f"""
You are a local privacy-first career assistant for a candidate with this profile:
{CANDIDATE_PROFILE}

Target Organization: {company_name}
Public Website Summary: {site_summary}

TASK 1 (RELEVANCE FILTER):
Determine if this is a legitimate MEDIUM or LARGE corporate organization (any sector: finance, holding, logistics, healthcare, energy, real estate, tech, industrial) likely to maintain an IT/Cybersecurity function.
If it is a tiny local retail shop, restaurant, or broken/spam site -> set "skip": true.

TASK 2 (DRAFT GENERATION - only if skip is false):
{lang_instruction}
Rules:
1. 4 to 6 concise sentences. Professional, direct, zero clichés.
2. Connect the candidate's Cybersecurity & Infrastructure Security strengths to the organization's actual sector.
3. Mention that the CV is attached for entry-level Cybersecurity, Junior Security Engineer, or Tamheer opportunities.

Return valid JSON ONLY:
{{"skip": false, "reason": "short reason", "subject": "Email subject", "body": "Email body"}}
"""

    response = ollama.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format="json"
    )
    return json.loads(response["message"]["content"])


def get_drafts_folder(imap):
    status, folders = imap.list()
    if status == "OK":
        for f in folders:
            decoded = f.decode("utf-8", errors="ignore")
            if "\\Drafts" in decoded:
                folder_name = decoded.split(' "/" ')[-1].strip().strip('"')
                return f'"{folder_name}"'
    return '"[Gmail]/Drafts"'


def save_to_gmail_drafts(to_email, subject, body, cv_path, lang="EN"):
    msg = MIMEMultipart()
    msg["From"] = GMAIL_USER
    msg["To"] = to_email
    msg["Subject"] = Header(subject, "utf-8")

    direction = "rtl" if lang == "AR" else "ltr"
    align = "right" if lang == "AR" else "left"
    html_body = body.replace("\n", "<br>")
    html_content = f"""
    <html>
      <body dir="{direction}" style="font-family: Tahoma, Arial, sans-serif; font-size: 14px; line-height: 1.8; text-align: {align}; color: #111;">
        {html_body}
      </body>
    </html>
    """
    msg.attach(MIMEText(html_content, "html", "utf-8"))

    if os.path.exists(cv_path):
        with open(cv_path, "rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf")
            part.add_header("Content-Disposition", "attachment", filename=os.path.basename(cv_path))
            msg.attach(part)

    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login(GMAIL_USER, GMAIL_APP_PASSWORD.replace(" ", ""))
    drafts_folder = get_drafts_folder(imap)
    imap.append(drafts_folder, "", imaplib.Time2Internaldate(time.time()), msg.as_bytes())
    imap.logout()


def main():
    print(
        "\n" + "=" * 54 + "\n"
        "  Privacy-First Local AI Agent | By Nasser Ezzi\n"
        "  Mode: Zero-Cloud (Ollama) | HITL Drafts Only\n"
        + "=" * 54 + "\n"
    )
    validate_config()
    processed = load_processed_emails()

    for query in SEARCH_QUERIES:
        print(f"\n[*] Searching directory for: {query}")
        companies = scrape_directory(query, MAX_COMPANIES_PER_QUERY)

        for comp in companies:
            email_addr, summary = extract_emails_and_summary(comp["website"])
            if not email_addr:
                print(f"[-] No public email found for: {comp['website']}")
                continue
            if email_addr in processed:
                print(f"[!] Already processed: {email_addr}")
                continue

            print(f"[*] Analyzing locally via {OLLAMA_MODEL}: {email_addr} ...")
            try:
                result = filter_and_generate_draft(comp["name"], summary, EMAIL_LANGUAGE)
                if result.get("skip"):
                    print(f"[SKIP] Filtered out ({result.get('reason', 'not relevant')})")
                    continue

                save_to_gmail_drafts(email_addr, result["subject"], result["body"], CV_FILE_PATH, EMAIL_LANGUAGE)
                save_processed_email(email_addr, comp["name"])
                processed.add(email_addr)
                print(f"[✓] Draft saved to Gmail for: {email_addr}")
            except Exception as e:
                print(f"[X] Error with {email_addr}: {e}")


if __name__ == "__main__":
    main()
