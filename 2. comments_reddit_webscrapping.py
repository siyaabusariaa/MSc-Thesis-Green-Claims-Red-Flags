import requests
import pandas as pd
import time
import os
from datetime import datetime, timezone
import json

POSTS_PATH = "data/posts_raw.csv"
COMMENTS_PATH = "data/comments_raw.csv"
CHECKPOINT_FILE = "data/checkpoint.json"

BASE_URL = "https://arctic-shift.photon-reddit.com"

POST_META_COLS = ["id", "title", "score", "num_comments", "subreddit",
                  "matched_keyword", "created_utc", "author", "link_flair_text",]

SESSION = requests.Session()

# User Agent is what Arctic Shift sees when this code makes requests
SESSION.headers.update({"User-Agent": "thesis-scraper/1.0 (RSM academic research for thesis)"})

def get(endpoint, params, retries=7):
    url = BASE_URL + endpoint
    wait= 3

    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=60)

            if resp.status_code == 200:
                return resp.json()

            elif resp.status_code == 429:
                print(f"[rate limit] waiting {wait}s...")
                time.sleep(wait)
                wait =min(wait*2, 120)

            elif resp.status_code >= 500:
                print(f"[server error] {resp.status_code}")
                time.sleep(wait)
                wait =min(wait*2, 120)

            else:
                print(f"[HTTP {resp.status_code}] unexpected error")
                print(f"[API response] {resp.text}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"[request error] {e}")
            time.sleep(wait)
            wait =min(wait*2, 120)

    print(f"[max retries] reached, {retries} attempts")
    return None

print("HTTP helper ready to go")

"""The code below retrieves all comments given specified posts. Artic Shift API returns comments in a tree like structure, because comments can have nested replies. This code puts all comments into a list, where each row is one comment, hence constructing the comment level dataset. Further details of this can be found in the following link in the Comments tree section:(https://github.com/ArthurHeitmann/arctic_shift/tree/master/api)"""

def flatten_comment_tree(nodes, output, depth=0):
    for node in nodes:
        if node.get("kind") == "more":
            continue
        comment = {k:v for k, v in node.items() if k != "replies"}
        comment["depth"] = depth
        output.append(comment)

        replies =node.get("replies",[])
        if replies:
            flatten_comment_tree(replies, output, depth+1)

def get_comments(post_id):
    params={"link_id": f"t3_{post_id}",
        "limit": 9999,
        "start_breadth": 9999,
        "start_depth": 9999,}

    data= get("/api/comments/tree", params)
    if not data:
        return []

    raw =data.get("data",[])
    flat=[]
    flatten_comment_tree(raw, flat)
    return flat

print("Comment function ready to go")

"""The code below collects the comments for every unique post. This code prints the progress every 50 posts, so that I am able to keep track of the progress."""

posts_df = pd.read_csv(POSTS_PATH)
all_posts=posts_df.set_index("id").to_dict("index")


print("="*50)
print("Step 2: Collect the comments")
print(f"Posts to collect comments from: {len(all_posts)}")
print("="*50)

POST_META_COLS = ["id", "title", "score", "num_comments", "subreddit",
                  "matched_keyword", "created_utc", "author", "link_flair_text",]

#The code saves its progress; list of post IDs that were scrapped along with the comments collected so far.
# This so that in case of a crash, when the scraper runs again, the srcapper skips the posts/comments which were
# already saved.

#Load the checkpoint if it exists; this is in case of a crash
try:
    with open(CHECKPOINT_FILE, "r") as f:
        checkpoint = json.load(f)
    all_comments = checkpoint["comments"]
    completed_ids = set(checkpoint["completed_ids"])
    print(f"Resuming from checkpoint: {len(completed_ids)} posts and {len(all_comments)} comments collected")
except FileNotFoundError:
    all_comments = []
    completed_ids = set()
    print("Starting from scratch")

post_ids=list(all_posts.keys())

for i, post_id in enumerate(post_ids,1):
    if post_id in completed_ids:
        continue

    post=all_posts[post_id]
    comments=get_comments(post_id)

    for comment in comments:
        for col in POST_META_COLS:
            comment[f"post_{col}"]=post.get(col)

    all_comments.extend(comments)
    completed_ids.add(post_id)

    if i%50==0 or i ==len(post_ids):
        with open(CHECKPOINT_FILE, "w") as f:
            json.dump({"completed_ids": list(completed_ids), "comments": all_comments}, f)

        print(f"[{i}/{len(post_ids)}] post {post_id}, {len(comments)} comments collected, & checkpoint saved")

    time.sleep(0.5)

print(f"\nTotal comments collected: {len(all_comments)}")

"""The code below cleans and saves all comments. It does so by removing deleted, removed, and empty comments which all happen quite frequently on Reddit. Following this, cleaned commenrs are saved to csv."""

comments_df= pd.DataFrame(all_comments)

#Make the time format readable again
if "created_utc" in comments_df.columns:
    comments_df["created_date"]= pd.to_datetime(comments_df["created_utc"], unit="s", utc=True)

if "body" in comments_df.columns:
    before = len(comments_df)
    comments_df = comments_df[comments_df["body"].isin(["[deleted]", "[removed]",""])==False]

    comments_df = comments_df.dropna(subset=["body"])
    print(f"Removed {before - len(comments_df)} deleted or empty comments")

comments_df.to_csv(COMMENTS_PATH, index = False)

print(f"Comments saved to: {COMMENTS_PATH}")
print(f"Total comments(number of rows): {len(comments_df)}")

"""The code below does a volume check and outputs a summary."""

print("="*50)
print("SCRAPE FINISHED, Summary:")
print("="*50)
print(f"Unique posts: {len(posts_df):,}")
print(f"Comments: {len(comments_df):,}")

if "post_subreddit" in comments_df.columns:
    print(f"\nComments per subreddit:")
    print(comments_df.groupby("post_subreddit").size().sort_values(ascending=False).to_string())