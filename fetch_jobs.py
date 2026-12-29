import json, hashlib, os, datetime, urllib.request, urllib.parse
from urllib.parse import quote_plus
import feedparser

def gnews(q):
    return f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=hi&gl=IN&ceid=IN:hi"

# (फीड का पता, राज्य का नाम)
FEEDS = [
    ("https://www.indgovtjobs.in/feeds/posts/default?alt=rss", "अखिल भारत"),
    (gnews("sarkari naukri OR sarkari bharti OR government vacancy"), "अखिल भारत"),
    (gnews("UPSC OR SSC OR railway OR IBPS recruitment notification"), "अखिल भारत"),
]
STATES = {
    "Bihar": "Bihar", "UP": "Uttar Pradesh", "Maharashtra": "Maharashtra",
    "Gujarat": "Gujarat", "Rajasthan": "Rajasthan", "MP": "Madhya Pradesh",
    "Delhi": "Delhi", "Haryana": "Haryana", "Punjab": "Punjab",
}
for short, full in STATES.items():
    FEEDS.append((gnews(f"{full} sarkari naukri bharti vacancy"), short))

KEEP_DAYS = 45

def uid(s):
    return hashlib.md5(s.encode()).hexdigest()[:12]

def load_old():
    try:
        return json.load(open("jobs.json", encoding="utf-8"))
    except Exception:
        return []

def send_telegram(job):
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    text = f"🆕 नई भर्ती ({job['state']})\n{job['title']}\n{job['link']}"
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=15)
    except Exception as e:
        print("telegram error", e)

old = load_old()
known_ids = {j["id"] for j in old}
known_titles = {j["title"].lower() for j in old}
new_jobs = []

for url, state in FEEDS:
    try:
        feed = feedparser.parse(url)
    except Exception as e:
        print("feed error", url, e)
        continue
    org = feed.feed.get("title", "सरकारी विभाग")
    for e in feed.entries:
        link, title = e.get("link"), e.get("title", "").strip()
        if not link or not title:
            continue
        i = uid(link)
        if i in known_ids or title.lower() in known_titles:
            continue
        pub = (datetime.datetime(*e.published_parsed[:6])
               if e.get("published_parsed") else datetime.datetime.utcnow())
        new_jobs.append({"id": i, "title": title, "org": org, "link": link,
                         "published": pub.isoformat(), "state": state,
                         "qualification": "", "posts": "", "lastDate": ""})
        known_ids.add(i)
        known_titles.add(title.lower())

cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=KEEP_DAYS)
all_jobs = [j for j in new_jobs + old
            if datetime.datetime.fromisoformat(j["published"]) > cutoff]

json.dump(all_jobs, open("jobs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for j in new_jobs:
    send_telegram(j)
print("नई भर्तियाँ:", len(new_jobs))