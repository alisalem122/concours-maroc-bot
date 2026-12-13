
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

SOURCES = {
    "Fonction publique d'État": "https://www.emploi-public.ma/fr/concours-liste?key_word=&stat=service_etat&corps=9904&region=0&datePicker=&date_from=&date_to=&procedure=avis",
    "Collectivités territoriales": "https://www.emploi-public.ma/fr/concours-liste?key_word=&stat=collec&corps=9904&region=0&datePicker=&date_from=&date_to=&procedure=avis",
    "Établissements publics": "https://www.emploi-public.ma/fr/concours-liste?key_word=&stat=etab_publics&corps=9904&region=0&datePicker=&date_from=&date_to=&procedure=avis&page=1",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ConcoursMarocBot/1.0)"
}

def telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message},
        timeout=30
    )
    response.raise_for_status()

def page_url(base_url, page):
    parsed = urlparse(base_url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    if "page" in params or page > 1:
        params["page"] = [str(page)]
    query = urlencode(params, doseq=True)
    return urlunparse(parsed._replace(query=query))

def get_announcements(source_name, base_url):
    announcements = []
    page = 1

    while page <= 30:
        url = page_url(base_url, page)
        response = requests.get(url, headers=HEADERS, timeout=40)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        links = soup.select('a[href*="/fr/"]')

        found = []
        for link in links:
            title = " ".join(link.get_text(" ", strip=True).split())
            href = link.get("href", "")

            if not title or len(title) < 12:
                continue
            if "concours-liste" in href or href.startswith("#"):
                continue

            if href.startswith("/"):
                href = "https://www.emploi-public.ma" + href

            if "emploi-public.ma" not in href:
                continue

            item = (title, href)
            if item not in found:
                found.append(item)

        if not found:
            break

        announcements.extend(found)
        page += 1

    return announcements, page - 1

def main():
    total_new = 0
    status = []
    errors = []

    for source_name, url in SOURCES.items():
        try:
            announcements, pages = get_announcements(source_name, url)
            status.append(f"{source_name}: {pages} page(s), {len(announcements)} lien(s)")
            print(status[-1])

            for title, link in announcements:
                message = (
                    f"📢 Concours Maroc\n\n"
                    f"Source: {source_name}\n"
                    f"{title}\n\n"
                    f"{link}"
                )
                telegram(message)
                total_new += 1

        except Exception as error:
            errors.append(f"{source_name}: {error}")
            print(errors[-1])

    report = (
        "🤖 Rapport quotidien - Concours Maroc\n\n"
        + "\n".join(status)
        + f"\n\nNouveaux liens détectés: {total_new}"
    )

    if errors:
        report += "\n\n⚠️ Erreurs:\n" + "\n".join(errors)

    telegram(report)

if __name__ == "__main__":
    main()
