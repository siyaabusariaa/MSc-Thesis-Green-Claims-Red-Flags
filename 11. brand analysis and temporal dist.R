#### BRAND ANALYSIS

library(dplyr)
library(stringr)
library(readr)

MASTER_df<-read.csv("data/masterdataset_features.csv", stringsAsFactors= FALSE)

fast_fashion_brands <- c("shein","h&m","zara","boohoo","primark","fashion nova", "asos",
                         "missguided","prettylittlething","forever 21", "forever21", "romwe", "zaful",
                         "mango","topshop","urban outfitters","pull and bear","bershka", "temu",
                         "brandy melville","cider", "newyorker") 

premium_brands <- c("nike","adidas","levi's", "levis", "ralph lauren","tommy hilfiger",
                    "uniqlo","gap","banana republic","north face", "arcteryx",
                    "columbia","puma","new balance","j crew","madewell" )

luxury_brands <- c("gucci","prada", "louis vuitton","lv","balenciaga", "chanel",
                    "dior", "hermes", "saint laurent", "ysl","burberry","fendi",
                    "celine", "givenchy", "bottega veneta", "valentino",
                    "loewe", "versace", "alexander mcqueen", "off white",
                    "off-white","rick owens", "comme des garcons","cdg",
                    "maison margiela", "margiela", "moncler", "stone island")

sustainable_brands <-c("patagonia","eileen fisher", "reformation", "everlane","allbirds",
                        "tentree","thought clothing","people tree","girlfriend collective",
                        "pact", "outerknown","veja","stella mccartney","mud jeans","vinted","depop")

same_name_map <-c("lv" ="louis vuitton",
                   "ysl"="saint laurent",
                   "off-white" ="off white",
                   "forever21"="forever 21",
                   "levis" = "levi's",
                   "cdg"= "comme des garcons",
                   "margiela" ="maison margiela")

all_brands <- data.frame(brand = c(fast_fashion_brands,premium_brands, luxury_brands,sustainable_brands),
                         category = c(rep("fast_fashion",length(fast_fashion_brands)), 
                                      rep("premium",length(premium_brands)),rep("luxury",length(luxury_brands)),
                                      rep("sustainable", length(sustainable_brands))), 
                         stringsAsFactors = FALSE)


#extracting the brand names
get_brand_name <-function(text) {
  if (is.na(text) || str_trim(text) == "") return(NA_character_)
  for (brand in all_brands$brand) {
    pattern <- paste0("\\b", str_escape(brand),"\\b") 
    # h&m special case because & breaks 
    if (brand == "h&m") pattern <- "h&m" 
    if (str_detect(str_to_lower(text), regex(pattern, ignore_case = TRUE))) { 
      canonical <- same_name_map[brand] 
      if (!is.na(canonical)) return(canonical) 
      return(brand) }} 
  return(NA_character_) 
}

cat("Getting brand names from comments..\n")
MASTER_df$brand_name<- sapply(MASTER_df$body, get_brand_name)

brand_df <- MASTER_df %>% filter(!is.na(brand_name))

summary_by_brand <- brand_df %>%
  group_by(brand_name) %>%
  summarise(mention_count = n(), avg_sentiment = round(mean(vader_score,na.rm = TRUE), 3),
            avg_accusation = round(mean(accusation_indicator, na.rm = TRUE), 3),
            .groups = "drop" ) %>% 
  arrange(desc(mention_count))

cat("Top 20 mentioned brands\n")
print(head(summary_by_brand, 20), n = 20)


#VADER score histogram
hist(MASTER_df$vader_score,
     breaks = 80,
     main   = "Distribution of VADER Sentiment Scores",
     xlab   = "VADER Score",
     ylab   = "Number of Comments")

abline(v= mean(MASTER_df$vader_score, na.rm = TRUE),col = "red", lty = 2, lwd = 1.5)
abline(v= median(MASTER_df$vader_score, na.rm = TRUE),col = "orange", lty = 2, lwd = 1.5)


#### TEMPORAL PATTERN OF POSTS
library(ggplot2) 
library(lubridate)

df <- read.csv("data/posts_for_stm.csv",stringsAsFactors = FALSE)
#converting month num back to dates
df$month_date <- as.Date("2022-01-01") + months(df$month_num - 1)

monthly <- df %>%
  group_by(month_date) %>%
  summarise(n_posts = n(),.groups = "drop") %>%
  arrange(month_date)

cat("Date range:",format(min(monthly$month_date), "%b %Y"),"to",format(max(monthly$month_date), "%b %Y"), "\n")

ggplot(monthly, aes(x = month_date, y = n_posts)) +
  geom_col(fill = "#4C72B0", width = 25) +
  scale_x_date(date_breaks = "3 months", date_labels = "%b %Y") +
  scale_y_continuous(labels = scales::comma) +
  labs(title = "Distribution of Posts across time",
       x = NULL,
       y = "Number of Posts") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1), 
        plot.title = element_text(face = "bold", size = 13),
        panel.grid.minor = element_blank())
