#This code creates a master dataset by combining the cleaned post dataset and cleaned comments dataset. This is dataset will be used to do feature engineering as well, and will be used in later steps for applying sentiment analysis (VADER)to comments, and performing the regression analysis. The outputs of STM analysis will be joined to this master dataset by using post id.

# Joining comment dataset and post dataset to create a master dataset

import pandas as pd

POSTS_IN= "data/posts_clean.csv"
COMMENTS_IN= "data/comments_clean.csv"
MASTER_OUT= "data/masterdataset.csv"

posts=pd.read_csv(POSTS_IN)
comments=pd.read_csv(COMMENTS_IN)

print(f"Number of posts: {len(posts)}")
print(f"Number of comments: {len(comments)}")

post_needed_cols=posts[["id", "is_self","month_year","month_num"]].rename(columns={
    "id":"post_id","is_self":"post_is_self","month_year":"post_month_year",
    "month_num":"post_month_num",})

before=len(comments)
comments=comments.merge(post_needed_cols, on="post_id", how="left")

print(f"Number of comments after merging: {len(comments)}, before was {before}")

unmatched=comments["post_is_self"].isna().sum()
if unmatched>0:
    print(f"Number of unmatched comments: {unmatched}")
    comments=comments.dropna(subset=["post_is_self"])

comments.to_csv(MASTER_OUT, index=False)
print(f"saved {len(comments)} rows")