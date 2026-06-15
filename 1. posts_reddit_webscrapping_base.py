#!pip install requests pandas
import requests
import pandas as pd
import time
import os
from datetime import datetime, timezone
import json

"""This block of the code specifies the keywords posts should include, and which subreddits are to be scrapped from."""

BASE_URL = "https://arctic-shift.photon-reddit.com"

# convert to Unix timestamp, used by API, and help identify time with a unique stamp

def to_utc_timestamp(date_str):
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())

AFTER_DATE  = "2022-01-01"
BEFORE_DATE = "2025-01-01"

AFTER_TS  = to_utc_timestamp(AFTER_DATE)
BEFORE_TS = to_utc_timestamp(BEFORE_DATE)

print(f"Scraping from: {AFTER_DATE}({AFTER_TS}) till {BEFORE_DATE}({BEFORE_TS})")

#Specifying subreddits
SUBREDDITS = ["sustainablefashion","fastfashion", "Anticonsumption","femalefashionadvice","malefashionadvice","BuyItForLife", "ZeroWaste", "ethicalfashion"]

#Keywords buckets
#Bucket 1: Sustainability discussion / claim words
BUCKET_1 = ["sustainable","sustainability","eco", "eco-friendly", "recycled", "organic",
            "biodegradable" ,"circular", "closed loop", "secondhand", "upcycled", "net zero","carbon neutral","offset",
            "ethical","conscious", "greenwashing", "greenwash", "sustainably made","plant based", "vegan leather","slow fashion",
            "thrift","B Corp", "carbon footprint","responsible", "climate", "fast fashion","wasteful","emissions", "emission",
            "microplastics", "overproduction", "deadstock", "resale","natural fiber", "durable","sweatshop",]

BUCKET_2 = ["certified", "audit", "transparency", "fair trade", "verified", "supply chain", "certification",
            "vetted","evidence", "proof", "third party", "accountability", "CSR", "sourcing","regulation",
            "sustainability label", "disclosure", "lifecycle","responsible"]

ALL_KEYWORDS= list(dict.fromkeys(BUCKET_1 +BUCKET_2))

print(f"Total keywords:{len(ALL_KEYWORDS)}")
print(f"Subreddits: {SUBREDDITS}")

OUTPUT_DIR = "data"
os.makedirs(OUTPUT_DIR, exist_ok=True)
print(f"Output will be saved to: {OUTPUT_DIR}/")

"""This is a helper function in case something silently breaks. As Arctic shift is a free API, if there are too many post requests, this part of the code helps with handling that. If there is an error, the helper function catches them, and automatically handles them by waiting before retrying the request. This is especially helpful, as it prevents data from getting lost. Additonally, helper functions are common to have for high volume scrapping. This is a HTTP helper since Arctic Shift follows this standard; as such HTTP codes 429 (rate limited), 5xx (server error), and 200 (success) have been included in the helper section."""

SESSION = requests.Session()

# User Agent is what Arctic Shift sees when this code makes requests
SESSION.headers.update({"User-Agent": "thesis-scraper/1.0 (RSM academic research for thesis)"})

def get(endpoint, params, retries=5):
    url = BASE_URL + endpoint
    wait= 2

    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=30)

            if resp.status_code == 200:
                return resp.json()

            elif resp.status_code == 429:
                print(f"[rate limit] waiting {wait}s...")
                time.sleep(wait)
                wait *= 2

            elif resp.status_code >= 500:
                print(f"[server error] {resp.status_code}")
                time.sleep(wait)
                wait *= 2

            else:
                print(f"[HTTP {resp.status_code}] unexpected error")
                print(f"[API response] {resp.text}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"[request error] {e}")
            time.sleep(wait)
            wait *= 2

    print(f"[max retries] reached, {retries} attempts")
    return None

print("HTTP helper ready to go")

"""The code below is a function which for a given subreddit, searches for all posts within the time range that match the given keyword."""

def search_posts(subreddit, keyword, after_ts, before_ts, limit=100):
    posts=[]

    current_before = before_ts

    while True:
        params = {
            "subreddit": subreddit,
            "query" : keyword,
            "after" : after_ts,
            "before" : current_before,
            "limit" : limit,
            "sort": "desc",
            "fields": "id,title,selftext,author,created_utc,score,num_comments,url,link_flair_text",}

        data = get("/api/posts/search", params)
        if not data:
            break

        batch = data.get("data", [])
        if not batch:
            break

        posts.extend(batch)

        oldest_utc =batch[-1].get("created_utc")
        if not oldest_utc or oldest_utc <= after_ts:
            break

        current_before = oldest_utc
        time.sleep(0.5)

    return posts

print(f"Post function ready to go")

"""!!!!!TEST CELL!!!!! Run before final scrape. Do not run during final scrape as it will waste API calls."""

#test= search_posts("sustainablefashion", "greenwashing", AFTER_TS, BEFORE_TS)
#print(len(test))
#print(test[0])

#for sub in SUBREDDITS:
#    test=search_posts(sub, "greenwashing", AFTER_TS, BEFORE_TS, limit=5)
#    print(f"r/{sub}: {len(test)} posts found")

"""The code below collects all unique posts since a scraped post might contain multiple of words in the dictionary buckets. For example, the same post might be in the dataset twice since it contains 'sustainable' and 'eco-friendly' but should only appear in the dataset once."""

# for formatting reasons
print("="*50)
print("Step 1: Collect the posts")
print(f"Subreddits: {len(SUBREDDITS)}")
print(f"Keywords: {len(ALL_KEYWORDS)}")
print(f"Date range: {AFTER_DATE} -> {BEFORE_DATE}")
print("="*50)

all_posts={}

for sub in SUBREDDITS:
    print(f"\n r/{sub}")

    for kw in ALL_KEYWORDS:
        posts=search_posts(sub, kw, AFTER_TS, BEFORE_TS)

        new=0
        for post in posts:
            pid = post.get("id")
            if pid and pid not in all_posts:
                post["subreddit"]=sub
                post["matched_keyword"]=kw
                all_posts[pid]=post
                new += 1
        if posts:
            print(f"'{kw}' -> {len(posts)} posts,  {new} new")

        #pause between keywords to give system time
        time.sleep(0.3)

print(f"\nTotal posts collected (unique): {len(all_posts)}")

"""The code below saves the posts scrapped in a csv format along with meta data. The posts are saved immediately and seperately to the comment scrapping logic. This is done so that if an error or crash occurs when srcapping the comments, that the post csv will remian unaffected."""

posts_df=pd.DataFrame(list(all_posts.values()))

if "created_utc" in posts_df.columns:
    posts_df["created_date"]= pd.to_datetime(posts_df["created_utc"], unit="s", utc=True)

posts_path=os.path.join(OUTPUT_DIR, "posts_raw.csv")
posts_df.to_csv(posts_path, index=False)
print(f"Posts saved to: {posts_path}")
print(f"Total posts(number of rows): {len(posts_df)}")
print(f"\nPosts per subreddit:")
print(posts_df.groupby("subreddit").size().sort_values(ascending=False))