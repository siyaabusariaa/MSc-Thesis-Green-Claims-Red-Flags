install.packages("stm")
install.packages("dplyr")
install.packages("ggplot2")
install.packages("rlang")

library(stm)
library(dplyr)
library(ggplot2)

#setwd("/Users/siya/Desktop/Thesis/Code/")

########## 1
POSTS_IN <- "data/posts_for_stm.csv"

#k is the number of topics (WHEN DOING THE SEARCH K STEP; not to run for final model)
#K_SEARCH <- c(5,7,10,12,15,18,20)

df<-read.csv(POSTS_IN, stringsAsFactors = FALSE)
cat(nrow(df), "posts loaded\n")

#remove duplicate ESG promo material found in previous run of 12 topics and extracted posts
# this promo is from a company called Inrate and posts are exlcuded since this isn't
# an organic community post. Repeated promo material led to a whole topic being only about this post
# leading to data quality problems and incorrect topic identification
esg_promo_spam<- "(?i)(inrate|esg rating|esg integration|impact invest)"
df<-df[!grepl(esg_promo_spam, df$text, perl=TRUE),]
cat(nrow(df), "posts after removing Inrate Promo Content\n")

survey_posts<- "(?i)(dissertation|participate in my|participate in our|fill out my|
fill out our|survey link)"
df<-df[!grepl(survey_posts, df$text, perl=TRUE),]
cat(nrow(df), "posts after removing survey requests\n")


#these custom stop words are excluded from the topic finding since they
# are very common in reddit data, and some words also were exaclty used 
# to find the reddit posts
custom_stopwords<- c("sustainable","sustainability","fashion","greenwashing","greenwash",
                     "greenwashed", "reddit", "post", "comment", "thread", "edit","survey",
                     "questionnaire")

#This is the text processor
processed <- textProcessor(documents = df$text,metadata = df,lowercase=TRUE,removestopwords = TRUE,
                           removenumbers = TRUE,removepunctuation=TRUE,stem = TRUE,wordLengths = c(3,Inf),
                           customstopwords = custom_stopwords,verbose = FALSE)

cat("Vocab before pruning:", length(processed$vocab), "\n")

# Preparing documents 
# lower.thresh determines the threshold at which words are considered to be rare
# and are removed. These words then are not used to form topics and are absent from the 
# model
#plotRemoved(processed$documents, lower.thresh = seq(1,50, by =5))


########## 2
#NEED TO CHANGE LOWER THRESHOLD BASED ON GRAPH ABOVE. Graph inspected, threshold should be 10
out <- prepDocuments(processed$documents, processed$vocab, processed$meta, lower.thresh = 10)

cat("Vocab after pruning:", length(out$vocab),"\n")
cat("Documents (posts) kept:", length(out$documents), "\n")


########## 3 DO NOT RUN SECTION THREE FOR ACTUAL MODEL
# SEARCH K
# Actual topic search with different k
set.seed(1)
search <- searchK(out$documents, out$vocab, K=K_SEARCH, prevalence = ~subreddit + s(month_num), 
                  data = out$meta,init.type = "Spectral", verbose = TRUE)

plot_df <- as.data.frame(search$results)
plot_df$semantic_coherence <- as.numeric(plot_df$semcoh) 
plot_df$exclusivity <-as.numeric(plot_df$exclus)

ggplot(plot_df, aes(x = semantic_coherence, y = exclusivity, label = K)) + geom_point() + 
  geom_text(nudge_y = 0.02) + labs(x = "Semantic Coherence", y = "Exclusivity",
                                   title = "Model selection: exclusivity vs semantic coherence") +
  theme_minimal()


####### 4
### The semantic coherence and exclusivity graph shows that k=12 is the most optimal 
# choice of topics.

K_FINAL <-12
set.seed(1)
model<-stm(documents = out$documents, vocab = out$vocab,K=K_FINAL, prevalence = ~subreddit + s(month_num),
           data=out$meta,init.type = "Spectral", max.em.its = 150,verbose = TRUE)
saveRDS(model,"data/final_stm_model.rds")

#retrieving the most common words and ones used frequently in each topic 
labelTopics(model,n=10)

#getting posts per topic to double check and form topic labels.
for (k in 1:K_FINAL) {
  cat("\n Topic", k)
  print(findThoughts(model, texts =out$meta$text, n=3, topics=k)) }

#exporting the theta topic proportions matrix
theta_df <- as.data.frame(model$theta)
colnames(theta_df)<- paste0("topic_", 1:K_FINAL)
theta_df$id <- out$meta$id

write.csv(theta_df, "data/theta.csv", row.names = FALSE)