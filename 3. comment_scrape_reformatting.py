#The scrape below takes the comments_raw.csv file output from the 'comments_reddit_webscrapping.py' file. This file has all comment meta data in one single data coloumn, which this script unpacks, and organises in seperate coloumns per field. Below is an example of the 'messy'output in the data coloum
#{'_meta': {'retrieved_2nd_on': 1735706354}, 'all_awardings': [], 'approved_at_utc': None, 'approved_by': None, 'archived': False, 'associated_award': None, 'author': 'thefunbean', 'author_flair_background_color': None, 'author_flair_css_class': None, 'author_flair_richtext': [], 'author_flair_template_id': None, 'author_flair_text': None, 'author_flair_text_color': None, 'author_flair_type': 'text', 'author_fullname': 't2_4ctv9ra1', 'author_is_blocked': False, 'author_patreon_flair': False, 'author_premium': False, 'awarders': [], 'banned_at_utc': None, 'banned_by': None, 'body': "Boden dress, bought secondhand. Tights I've had for who knows long from the brand From Rachel, and booties that I've also had forever.", 'can_gild': False, 'can_mod_post': False, 'collapsed': False, 'collapsed_because_crowd_control': None, 'collapsed_reason': None, 'collapsed_reason_code': None, 'comment_type': None, 'controversiality': 0, 'created': 1735576735, 'created_utc': 1735576735, 'distinguished': None, 'downs': 0, 'edited': False, 'gilded': 0, 'gildings': {}, 'id': 'm4jlq40', 'is_submitter': False, 'likes': None, 'link_id': 't3_1hpntig', 'locked': False, 'mod_note': None, 'mod_reason_by': None, 'mod_reason_title': None, 'mod_reports': [], 'name': 't1_m4jlq40', 'no_follow': True, 'num_reports': None, 'parent_id': 't3_1hpntig', 'permalink': '/r/SustainableFashion/comments/1hpntig/waywt_sustainable_edition/m4jlq40/', 'removal_reason': None, 'replies': '', 'report_reasons': None, 'retrieved_on': 1735576754, 'saved': False, 'score': 1, 'score_hidden': False, 'send_replies': True, 'stickied': False, 'subreddit': 'SustainableFashion', 'subreddit_id': 't5_3iskp', 'subreddit_name_prefixed': 'r/SustainableFashion', 'subreddit_type': 'public', 'top_awarded_type': None, 'total_awards_received': 0, 'treatment_tags': [], 'unrepliable_reason': None, 'ups': 1, 'user_reports': []}*

import pandas as pd
import ast

INPUT_PATH= "data/comments_raw.csv"
OUTPUT_PATH= "data/comments_columns.csv"

COMMEN_KEEP_FIELDS=["id","body","author","created_utc", "score", "parent_id",
                    "link_id", "subreddit", "controversiality","is_submitter","distinguished",]

#Loading the data
print(f"Loading data from {INPUT_PATH}")
df= pd.read_csv(INPUT_PATH,on_bad_lines="skip")
print(f"Loaded {len(df)} rows")
print(f"Columns: {df.columns.tolist()}")

"""We unpack the data here and extract the coloumns needed"""

print(f"\nUnpacking 'data' column")
extracted_rows=[]
parse_errors=0

for i, row_string in enumerate(df["data"]):
    try:
        #ast.literal eval converts string format to python dictionary format
        parsed=ast.literal_eval(row_string)
        row= {field: parsed.get(field) for field in COMMEN_KEEP_FIELDS}
    except (ValueError, SyntaxError):
        row= {field: None for field in COMMEN_KEEP_FIELDS}
        parse_errors+=1

    extracted_rows.append(row)

    if (i+1)%10000==0:
        print(f"Processed {i+1} rows")

print(f"Parsed {len(extracted_rows)} rows")
print(f"Errors parsing {parse_errors} rows")
comment_fields_df=pd.DataFrame(extracted_rows)

post_meta_cols=["post_title","post_score", "post_num_comments","post_subreddit",
                "post_matched_keyword", "post_created_utc","post_author","post_link_flair_text",]

comment_fields_df["depth"]=df["depth"].values

for col in post_meta_cols:
    if col in df.columns:
        comment_fields_df[col]=df[col].values

# Extracting post_id of parent post
comment_fields_df["post_id"]=comment_fields_df["link_id"].str.replace("t3_", "", regex=False)
clean_df=comment_fields_df

#making the data readable in a human format
if "created_utc" in clean_df.columns:
    clean_df["created_utc"]=pd.to_datetime(clean_df["created_utc"], unit="s", utc=True)

#removing comments in the dataset that are removed, empty, or deleted.
before=len(clean_df)
clean_df=clean_df[~clean_df["body"].isin(["[removed]", "[deleted]", ""])]
clean_df=clean_df.dropna(subset=["body"])
after=len(clean_df)
print(f"Removed {before-after} deleted/removed/null comments")

clean_df.to_csv(OUTPUT_PATH, index=False)
print(f"File saved")

print(f"Total comments (cleaned): {len(clean_df):,}")
print(f"Sample row")
print(clean_df["body"].iloc[0])