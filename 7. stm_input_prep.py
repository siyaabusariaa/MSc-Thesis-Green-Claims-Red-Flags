import pandas as pd
import re
import html

POSTS_IN=pd.read_csv("data/posts_clean.csv")
POSTS_OUT="data/posts_for_stm.csv"

print(f"{len(POSTS_IN)} posts loaded")

# for STM, the title of the reddit post and the the body are combined since both
# contain topic signals. This is conventional when applying STM. Also, noise from the
# post body such as URLs, reddit tags, bot messages, etc. need to be removed.

def combine_text(row):
    title=str(row["title"]) if pd.notna(row["title"]) else ""
    selftext= str(row["selftext"]) if pd.notna(row["selftext"]) else ""
    return (title + " " + selftext).strip()

def clean_post_for_stm(text):
    text=html.unescape(text)
    text=re.sub(r"https?://\S+|www\.\S+", "", text)
    text=re.sub(r"\[(deleted|removed)\]", " ", text, flags=re.IGNORECASE)
    text=re.sub(r"[^\w\s]","", text)
    text=re.sub(r"\s+", " ", text)

    return text.strip()

POSTS_IN["text"]=POSTS_IN.apply(combine_text, axis=1)
POSTS_IN["text"]=POSTS_IN["text"].apply(clean_post_for_stm)

POSTS_IN=POSTS_IN[~POSTS_IN["text"].str.contains("guidelinez", case=False, na=False)]
print(f"{len(POSTS_IN)} posts after removing the bot posts")

POSTS_IN=POSTS_IN[~POSTS_IN["text"].str.contains("The AllNatural Edible Solution for Soap Deodorant and Toothpaste", case=False, na=False)]
print(f"{len(POSTS_IN)} posts after the spam posts")


POSTS_IN=POSTS_IN[["id","subreddit","text","month_num"]]

before=len(POSTS_IN)
POSTS_IN=POSTS_IN.drop_duplicates(subset="text")
print(f"Dropped {before - len(POSTS_IN)} posts")
POSTS_IN.to_csv(POSTS_OUT, index=False)