#Regression
library(stm)
library(dplyr)
library(ggplot2)
#install.packages("scales")
library(scales)

#re-running from .rds file

POSTS_IN <- "data/posts_for_stm.csv"

df<-read.csv(POSTS_IN, stringsAsFactors = FALSE)
cat(nrow(df), "posts loaded\n")

esg_promo_spam<- "(?i)(inrate|esg rating|esg integration|impact invest)"
df<-df[!grepl(esg_promo_spam, df$text, perl=TRUE),]
cat(nrow(df), "posts after removing Inrate Promo Content\n")

survey_posts<- "(?i)(dissertation|participate in my|participate in our|fill out my|
fill out our|survey link)"
df<-df[!grepl(survey_posts, df$text, perl=TRUE),]
cat(nrow(df), "posts after removing survey requests\n")

##
custom_stopwords<- c("sustainable","sustainability","fashion","greenwashing","greenwash",
                     "greenwashed", "reddit", "post", "comment", "thread", "edit","survey",
                     "questionnaire")

processed <- textProcessor(documents = df$text,metadata = df,lowercase=TRUE,removestopwords = TRUE,
                           removenumbers = TRUE,removepunctuation=TRUE,stem = TRUE,wordLengths = c(3,Inf),
                           customstopwords = custom_stopwords,verbose = FALSE)

out <- prepDocuments(processed$documents, processed$vocab, processed$meta, lower.thresh = 10)

cat("Documents (posts) kept:", length(out$documents), "\n")


##
model<-readRDS("data/final_stm_model.rds")

cat("Model document number:", model$settings$dim$N, "\n")
cat("Out document number:", length(out$documents), "\n")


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


#### Topic prevalanece for full subreddit dataset

topic_labels<-c(topic_1="(1) Secondhand and Resale shopping",
                topic_2="(2) Durable footwear",
                topic_3="(3) General discussion",
                topic_4="(4) Anti-consumption and responsible gifting",
                topic_5="(5) Product repair and refurbishment",
                topic_6="(6) Durable product recommendations",
                topic_7="(7) Industry and supply chain sustainability",
                topic_8="(8) Fashion style and quality reviews",
                topic_9="(9) Zero waste and plastic-free alternatives",
                topic_10="(10) Eco-friendly materials and fabrics",
                topic_11="(11) Ethical fashion and fast fashion",
                topic_12="(12) Recycling and vegan materials"
)

theta_matrix<- model$theta
mean_theta<- colMeans(theta_matrix)

prevalence_df<- data.frame(topic_num= 1:K_FINAL, topic_name=unname(topic_labels),
                           mean_theta=mean_theta)

#arrnage in a descending order
prevalence_df <-prevalence_df[order(-prevalence_df$mean_theta),]
prevalence_df$topic_name <-factor(prevalence_df$topic_name,levels = prevalence_df$topic_name)


p_prevalence <-ggplot(prevalence_df,aes(x = topic_name,y=mean_theta))+ 
  geom_col(fill="#2C7BB6", width = 0.7)+geom_text(aes(label = sprintf("%.1f%%", mean_theta * 100)),
                                                  hjust = -0.1, size = 3.2, colour = "grey30") + 
  coord_flip() +scale_y_continuous(labels =scales::percent_format(accuracy=1),
                                   limits= c(0,max(prevalence_df$mean_theta)*1.15), 
                                   expand= c(0, 0)) +
  labs(title ="Topic Prevalence across Reddit Corpus",
       x = NULL, y = expression(bar(theta)[k]~"(mean topic proportion)")) +
  theme_minimal(base_size =12)+ theme(plot.title=element_text(face ="bold",size = 13),
                                      plot.subtitle =element_text(colour ="grey50", size = 10),
                                      axis.text.y = element_text(size = 10),panel.grid.major.y=element_blank())

print(p_prevalence)
  
