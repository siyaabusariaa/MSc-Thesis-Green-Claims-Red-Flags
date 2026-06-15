#This code build the variables acusation indicator, brand indicator, sentiment score. The
#first variable is binary and will be built by going through the body of all comments, and
#seieng if any words from the acusation dictionary are included. The sentiment score will be built by applying VADER; this model analyses how negative a comment is and gives it a score ranging from -1 to 1. Finally, the brand mention variable is binary is built by assesing whether comment bodies mention brand names, and if so, what category of brand (e.g fast fashion, mainstream, sustainable).

import pandas as pd
import re
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

MASTER_IN= "data/masterdataset.csv"
FEATURES_OUT="data/features.csv"

df=pd.read_csv(MASTER_IN)
print(f"{len(df)} rows loaded")

"""Accusation Indicator. This will be used as a dependent variable in the regression. It takes the value 1 if the comment contains a term from the acusation dictionary."""

ACCUSATION_TERMS=[#greenwashing terms
                  "greenwashing", "greenwash", "greenwashed", "greenwasher", "ecowashing",
                  "eco washing","woke washing","wokewashing","eco fraud", "climate washing",
                  "whitewashing", "whitewash",
                  # calling out deception
                  "misleading","deceptive","false claim", "false claims", "false advertising",
                  "not actually sustainable", "not really sustainable","not truly sustainable",
                  "smoke and mirrors","half truth", "unverifiable",
                  "can't verify","deception", "deceive", "deceiving", "false promise", "false promises",
                  "corporate spin", "misleads", "hypocrisy", "hypocritical", "hypocrite", "double standard", "double standards",
                  # marketing critique
                  "pr stunt", "marketing ploy", "marketing gimmick","marketing spin",
                  "just marketing", "only marketing", "performative","virtue signalling",
                  "virtue signaling","empty promise", "empty promises",
                  # green language
                  "green scam", "green lie", "green lies", "fake sustainability",
                  "fake sustainable","sustainability scam",
                  "never sustainable","can't be sustainable", "will never be sustainable",
                  #accountability language
                  "hold accountable",
                  #vagueness critique
                  "buzzword", "buzzwords","just a label",]

#.escape handles special characters such as !, @, etc. While .ignorecase ignores
# the capitalisation of words when matching the comment body to the accusaion dictionary
#\b makes sure that the exact words are matched, for example, it ensures that the word
# 'supplies' is not picked up because 'lies' is in the dictionary
ACCUSATION_PATTERNS=[]
for term in ACCUSATION_TERMS:
  ACCUSATION_PATTERNS.append(re.compile(r'\b'+re.escape(term)+r'\b', re.IGNORECASE))

#Look for the words
def flag_accusation(text):
  if not isinstance(text,str) or not text.strip():
      return 0

  for pattern in ACCUSATION_PATTERNS:
    if pattern.search(text):
      return 1
  return 0

# this returns all the matched words in the comment body that were in the accusation dictionary
def get_matched_words(text):
    if not isinstance(text,str) or not text.strip():
        return ""

    matched_words=[]

    for term,pattern in zip(ACCUSATION_TERMS,ACCUSATION_PATTERNS):
        if pattern.search(text):
          matched_words.append(term)
    return ",".join(matched_words)

df["accusation_indicator"]=df["body"].apply(flag_accusation)
df["accusation_words"]=df["body"].apply(get_matched_words)

print(f"{df["accusation_indicator"].sum()} out of {len(df)} comments)")
print(f"Rate is {df["accusation_indicator"].mean()}")

"""Section for Sentiment Analysis"""

analyzer=SentimentIntensityAnalyzer()

#This is sentiment variable which is the dependent variable for one of the two regressions
# in this thesis. The score ranges from -1 to 1.
def get_all_vader_scores(text):
    if not isinstance(text,str) or not text.strip():
        return 0.0, 0.0, 0.0
    scores=analyzer.polarity_scores(text)
    return scores["compound"], scores["neg"], scores["pos"]

print("Applying VADER")

#Using one get function, with three calls toqucikly retrieve outputs, insetad of have three separate get functions
# that need to iterate over all coloumns three times
results=df["body"].apply(get_all_vader_scores)
df["vader_score"]=results.str[0]
df["vader_negative"]=results.str[1]
df["vader_positive"]=results.str[2]

positive_comments=(df["vader_score"]>0.05).mean()
negative_comments=(df["vader_score"]<-0.05).mean()
neutral_comments=1-positive_comments-negative_comments

print(f"Positive comments: {positive_comments}")
print(f"Negative comments: {negative_comments}")
print(f"Neutral comments: {neutral_comments}")
print(f"Mean score: {df["vader_score"].mean()}")

"""Brand mention variable"""

FAST_FASHION_BRANDS=["shein","h&m", "zara","boohoo", "primark","fashion nova",
                     "asos","missguided","prettylittlething","forever 21", "forever21",
                     "romwe","zaful", "mango", "topshop", "urban outfitters","pull and bear",
                     "bershka","temu","brandy melville","cider","newyorker",]

PREMIUM_BRANDS=["nike","adidas","levi's", "levis", "ralph lauren",
                "tommy hilfiger","uniqlo", "gap","banana republic","north face",
                "arcteryx","columbia", "puma","new balance", "j crew", "madewell",]

LUXURY_BRANDS=["gucci","prada", "louis vuitton","lv","balenciaga","chanel", "dior","hermes",
               "saint laurent", "ysl", "burberry","fendi","celine", "givenchy", "bottega veneta",
               "valentino","loewe","versace","alexander mcqueen","off white","off-white",
               "rick owens","comme des garcons","cdg", "maison margiela","margiela","moncler",
               "stone island",]

SUSTAINABLE_BRANDS=["patagonia","eileen fisher","reformation","everlane", "allbirds",
                    "tentree","thought clothing","people tree","girlfriend collective",
                    "pact", "outerknown", "veja", "stella mccartney", "mud jeans","vinted",
                    "depop"]

def build_brands_mention(brand_list):
    mentions=[]
    for brand in brand_list:
        mentions.append(re.compile(r'\b'+re.escape(brand)+r'\b', re.IGNORECASE))
    return mentions

FAST_FASHION_MENTIONS=build_brands_mention(FAST_FASHION_BRANDS)
PREMIUM_MENTIONS=build_brands_mention(PREMIUM_BRANDS)
LUXURY_MENTIONS=build_brands_mention(LUXURY_BRANDS)
SUSTAINABLE_MENTIONS=build_brands_mention(SUSTAINABLE_BRANDS)
TOTAL_MENTIONS=FAST_FASHION_MENTIONS+PREMIUM_MENTIONS+LUXURY_MENTIONS+SUSTAINABLE_MENTIONS

#becomes 1 if a brand is mentioned in the comments
def flag_brand_mention(text):
    if not isinstance(text,str) or not text.strip():
        return 0
    for mentions in TOTAL_MENTIONS:
        if mentions.search(text):
            return 1
    return 0

def flag_fast_fashion(text):
    if not isinstance(text,str) or not text.strip():
        return 0
    for mentions in FAST_FASHION_MENTIONS:
        if mentions.search(text):
            return 1
    return 0

def flag_premium_fashion(text):
    if not isinstance(text,str) or not text.strip():
        return 0
    for mentions in PREMIUM_MENTIONS:
        if mentions.search(text):
            return 1
    return 0

def flag_luxury_fashion(text):
    if not isinstance(text,str) or not text.strip():
        return 0
    for mentions in LUXURY_MENTIONS:
        if mentions.search(text):
            return 1
    return 0

def flag_sustainable_fashion(text):
    if not isinstance(text,str) or not text.strip():
        return 0
    for mentions in SUSTAINABLE_MENTIONS:
        if mentions.search(text):
            return 1
    return 0

df["brand_mention"]=df["body"].apply(flag_brand_mention)
df["fast_fashion_mention"]=df["body"].apply(flag_fast_fashion)
df["premium_fashion_mention"]=df["body"].apply(flag_premium_fashion)
df["luxury_fashion_mention"]=df["body"].apply(flag_luxury_fashion)
df["sustainable_fashion_mention"]=df["body"].apply(flag_sustainable_fashion)

print(f"{df["brand_mention"].sum()} out of {len(df)} comments mention brands")
print(f"Any brand:{df["brand_mention"].mean()}")
print(f"Fast fashion:{df["fast_fashion_mention"].mean()}")
print(f"Premium fashion:{df["premium_fashion_mention"].mean()}")
print(f"Luxury fashion: {df["luxury_fashion_mention"].mean()}")
print(f"Sustainable fashion: {df["sustainable_fashion_mention"].mean()}")

"""Manual validation sample, of 200 random comments"""

flagged=df[df["accusation_indicator"]==1][["body", "accusation_words"]].copy()
validation_sample=flagged.sample(n=200, random_state=1)
validation_sample.to_csv("data/validation_sample.csv", index=True)

SAVE_COLUMNS=["id", "accusation_indicator","vader_score","vader_positive", "vader_negative", "brand_mention", "fast_fashion_mention",
              "premium_fashion_mention", "luxury_fashion_mention", "sustainable_fashion_mention"]
df[SAVE_COLUMNS].to_csv(FEATURES_OUT, index=True)

"""Some checks and data validation"""

from collections import Counter
all_matched_words = df ["accusation_words"].str.split(", ").explode()
print(Counter(all_matched_words).most_common(15))

MASTER = pd.read_csv("data/masterdataset.csv", index_col=0)
FEATURES = pd.read_csv("data/features.csv",index_col=0)
FINAL = MASTER.merge(FEATURES, on="id", how="left")
print(f"Missing values in accusation indicator:{FINAL['accusation_indicator'].isnull().sum()}")
FINAL.to_csv("data/masterdataset_features.csv",index=True)