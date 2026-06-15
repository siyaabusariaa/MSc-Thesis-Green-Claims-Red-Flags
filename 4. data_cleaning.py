#This code delete posts and comments from the dataset that were deleted or removed. Addtionally, words above a minimum word count are kept and comments below this threshold are deleted. Non-english rows are removed as well.
import os
import pandas as pd
from langdetect import detect, LangDetectException

USE_LANG_FILTER = True

#comments with less that 3 words are dropped
MIN_COMMENT_WORDS= 3

POSTS_IN= "data/posts_raw.csv"
COMMENTS_IN= "data/comments_columns.csv"
POSTS_OUT= "data/posts_clean.csv"
COMMENTS_OUT= "data/comments_clean.csv"

os.makedirs("data", exist_ok=True)

if USE_LANG_FILTER:
    def detect_lang(text):
        try:
            return detect(str(text)[:500])
        except LangDetectException:
            return "unknown"

"""Loading the csv files"""

posts=pd.read_csv(POSTS_IN)
comments=pd.read_csv(COMMENTS_IN)

raw_posts_num=len(posts)
raw_comments_num=len(comments)

print(f"{raw_posts_num} posts and {raw_comments_num} comments loaded")

"""Cleaning the posts dataset"""

# drop any duplicates
posts=posts.drop_duplicates(subset="id", keep="first")

#remove posts which were deleted or removed
DELETED_TEXT=["[deleted]","[removed]"]
before=len(posts)
posts=posts[~posts["selftext"].isin(DELETED_TEXT)]
after=len(posts)
print(f"{before-after} posts removed")

#removing posts written by automoderators. These are bots and automated messages which often
#communicated rules and reminders in subreddit discussions.
before=len(posts)
posts=posts[posts["author"]!= "AutoModerator"]
print(f"{before - len(posts)} posts dropped")

# posts on Reddit can either have a body because the author writes it, or have a body
# that is simply a link that the writer shares. The code below tags the posts, so that
# during STM, only posts with a proper text body are analysed
posts["is_self"]=(posts["selftext"].notna()& (posts["selftext"].str.strip()!=""))

#is_self means there is a body of the text
print(posts['is_self'].value_counts())


#creating variable month_year, and month_num to use in fixed effects and STM
posts["created_utc"]=pd.to_numeric(posts["created_utc"], errors="coerce")
posts["created_dt"]=pd.to_datetime(posts["created_utc"], unit="s", utc=True)
posts["month_year"]=posts["created_dt"].dt.to_period("M").astype(str)

min_year=posts["created_dt"].min().year
max_year=posts["created_dt"].max().year
print(f"Posts from {min_year} to {max_year}")

min_month=posts["created_dt"].dt.month[posts["created_dt"].idxmin()]

posts["month_num"]=(posts["created_dt"].dt.year-min_year)*12+(posts["created_dt"].dt.month-min_month)+1

# It is important to remove non english text, as STM requires this. Having a
# foreign language would distort the topic discovery of posts.

if USE_LANG_FILTER:
    print("Detecting posts language")
    post_text= posts["title"].fillna("")+ " " + posts["selftext"].fillna("")
    posts["lang"]=post_text.apply(detect_lang)

    before=len(posts)
    posts=posts[posts["lang"]=="en"]
    after=len(posts)
    print(f"{before-after} posts removed")
else:
    posts["lang"]="en"


# Keeping only the needed columns in the posts dataset
POSTS_KEEP=["id", "subreddit", "title", "selftext", "is_self", "author", "score",
            "num_comments", "url","link_flair_text", "matched_keyword", "created_utc",
            "created_dt", "month_year", "month_num", "lang",]

posts=posts[[c for c in POSTS_KEEP if c in posts.columns]]

"""Cleaning the comments dataset"""

#removing duplicates
comments=comments.drop_duplicates(subset="id", keep="first")

#removing comments made by automoderators. These are bots and posts rules and reminders
# in subreddit discussions. In
before=len(comments)
comments=comments[comments["author"]!= "AutoModerator"]
print(f"{before - len(comments)} comments dropped")

#drop short comments
comments["word_count"]=comments["body"].astype(str).str.split().str.len()
before=len(comments)
comments=comments[comments["word_count"]>=MIN_COMMENT_WORDS]
after=len(comments)
print(f"Comments dropped (under 3 words) {before-after}")

#Checking if comments are written in English
if USE_LANG_FILTER:
    print("Detecting comments language")

    #evaluate the first 300 characters of the the comment
    comment_text= comments["body"].astype(str).str[:300]
    comments["lang"]=comment_text.apply(detect_lang)
    before = len(comments)
    comments=comments[comments["lang"]=="en"]
    after=len(comments)
    print(f"{before-after} comments removed")
else:
    comments["lang"]="en"

#time formatting
comments["created_dt"] =pd.to_datetime(comments["created_utc"], utc=True)
comments["month_year"]=comments["created_dt"].dt.to_period("M").astype(str)


#Keep only columns we need
COMMENTS_KEEP=["id", "post_id", "body", "author", "subreddit", "score", "depth",
               "word_count", "link_id", "post_subreddit", "post_matched_keyword",
               "post_score", "post_num_comments", "post_author", "post_link_flair_text",
               "post_created_utc", "created_utc", "created_dt", "month_year", "lang",]

comments= comments[[c for c in COMMENTS_KEEP if c in comments.columns]]

"""The code below only keeps comments which have a parent post. In the data cleaning process, many posts are likely to be dropped, and it is important that comments with a removed parent post are removed too. This is because after topic modelling on the post level, the topic distribution will be assigned to the post's comments too."""

clean_post_ids = set(posts["id"])
before=len(comments)
comments= comments[comments["post_id"].isin(clean_post_ids)]
dropped_comments = before -len(comments)

print(f"{dropped_comments} comments dropped")

posts_with_comments= comments["post_id"].nunique()
posts_without_comments= len(posts)-posts_with_comments

print(f"{posts_with_comments} posts with comments(at least 1) and {posts_without_comments} posts without comments")

posts.to_csv(POSTS_OUT, index=False)
comments.to_csv(COMMENTS_OUT, index=False)

"""SUMMARY"""

#Raw inputs
print(f"SUMMARY")
print(f"RAW INPUT")
print(f"Posts: {raw_posts_num}")
print(f"Comments: {raw_comments_num}")

#cleaned inputs
print(f"CLEANED INPUT")
print(f"Posts: {len(posts)} ({len(posts)/raw_posts_num*100:.1f}% retained)")
print(f"Comments: {len(comments)} ({len(comments)/raw_comments_num*100:.1f}% retained)")

#By subreddit
#posts
print(posts["subreddit"].value_counts().to_string())
#comments
print(comments["subreddit"].value_counts().to_string())

#Time
print(f"Earliest post: {posts['created_dt'].min()}")
print(f"Latest post: {posts['created_dt'].max()}")

#Post type
Text_posts=posts["is_self"].sum()
Link_posts=(~posts["is_self"]).sum()
print(f"Text posts: {Text_posts} ,({Text_posts/len(posts)*100:.1f}%)")
print(f"Link posts: {Link_posts} ,({Link_posts/len(posts)*100:.1f}%)")