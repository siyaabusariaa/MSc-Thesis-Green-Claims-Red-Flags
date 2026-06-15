#install.packages("fixest")

library(dplyr)
library(fixest)
library(ggplot2)
library(tidyr)

MASTER_df<-read.csv("data/masterdataset_features.csv", stringsAsFactors = FALSE)
THETA<-read.csv("data/theta.csv", stringsAsFactors = FALSE)

cat("Master rows:",nrow(MASTER_df), "\n")
cat("Theta rows:",nrow(THETA), "\n")


#### JOINING THETA AND MASTER DATASET 

#Joiing theta matrix to the master file. Each row in the theta matrix corresponds
# to one post since STM was done at the post level, while each row in the master file 
# corresponds to one comment. So, the post thetas will be mapped to each comment 
# based on the post_id of each comment.
data<-MASTER_df %>% left_join(THETA,by=c("post_id" ="id"))

#during STM, some posts were filtered out. SO the code below checks how many comments
# dont have associated topics after the join
unmatched_comments<- sum(is.na(data$topic_1))
cat("Unmatched comments:",unmatched_comments, "\n")

#remove these unmatched topics since they can't be used in the regression 
# if they have the DV missing.
data<-data%>% filter(!is.na(topic_1))
cat("Comment count in final dataset for regression:", nrow(data), "\n")

###PREPPING VARIABLES TO USE IN FIXED EFFECTS
data$subreddit<-as.factor(data$subreddit)
data$month_num<-as.integer(data$post_month_num)
data$post_month_num<-as.factor(data$post_month_num)
data$post_is_self<- as.factor(data$post_is_self)

#DV and other variables 
data$accusation_indicator <-as.integer(data$accusation_indicator)
#the vader variable is already numeric for sure.

#### CHOOSING TOPICS TO BE INCLUDED IN MODEL
#Topic 7 is excluded as it is not interpretable. This is further discussed in the
# methodology section
# Topic 3 is taken as the reference category. It represents the generic conversation
# topic.Hence, there will be 10 topics in the final regresison model

#### MODELS

####### OLS SENTIMENT REGRESSIONS
cat("OLS SENTIMENT REGRESSION USING VADER", "\n")

#main sentiment
cat("Main sentiment model", "\n")
sentiment_model<-feols(vader_score ~ topic_1 + topic_2 + topic_4 + topic_5 + topic_6 +
                         topic_8 +topic_9 +topic_10+topic_11 + topic_12 + brand_mention + word_count +
                         post_is_self|subreddit + post_month_num,
                       data=data,cluster=~post_id)
summary(sentiment_model)

#brand type sentiment
cat("Sentiment model by brand type", "\n")
sentiment_model_brandtype<-feols(vader_score ~ topic_1 + topic_2 + topic_4 + topic_5 + topic_6 +
                         topic_8 +topic_9 +topic_10+topic_11 + topic_12 + word_count +
                         post_is_self +fast_fashion_mention + premium_fashion_mention +
                         luxury_fashion_mention + sustainable_fashion_mention|subreddit + post_month_num,
                       data=data,cluster=~post_id)
summary(sentiment_model_brandtype)


####### LOGISTIC ACCUSATION REGRESSION
cat("LOGISTIC ACCUSATION REGRESSION USING ACCUSATION BUCKET", "\n")
#main accusation
cat("Main accusation model", "\n")
accusation_model<- feglm(accusation_indicator ~ topic_1 + topic_2 + topic_4 + topic_5 + topic_6 + 
                           topic_8 +topic_9 +topic_10+topic_11 + topic_12 + brand_mention + word_count +
                          post_is_self|subreddit + post_month_num,
                         data=data,family=binomial(link = "logit"),cluster=~post_id)
summary(accusation_model)
#this makes the log odds ration above into a odd ratio which is more interpretatble  
exp(coef(accusation_model))



##### INTERACTION MODEL
unique(data$subreddit)
#Grouping subreddits into 3 groups for the interaction model. 
data <-data %>% mutate(subreddit_type= case_when(
  subreddit %in% c("Anticonsumption","ethicalfashion")~"Critical",
  subreddit %in% c("SustainableFashion", "ZeroWaste")~"Sustainability-focused",
  subreddit %in% c("femalefashionadvice","malefashionadvice","BuyItForLife")~"General",
  ))

data$subreddit_type<- factor(data$subreddit_type, levels=c("Critical","Sustainability-focused","General"))

cat("INTERACTION MODEL", "\n")
#the refernce subreddit category is the general one

cat("SENTIMENT INTERACTION MODEL", "\n")
# Sentiment regression

sentiment_model_interaction <- feols(vader_score ~ topic_1 +topic_2 + topic_4+topic_5 + 
                                       topic_6 +topic_8 + topic_9 +topic_10 +topic_11 +
                                       topic_12 + i(subreddit_type, topic_1, ref = "General") +
                                       i(subreddit_type,topic_2, ref = "General") +
                                       i(subreddit_type,topic_4, ref = "General") + 
                                       i(subreddit_type,topic_5, ref = "General")+ 
                                       i(subreddit_type,topic_6, ref = "General")+
                                       i(subreddit_type,topic_8, ref = "General")+
                                       i(subreddit_type,topic_9, ref = "General") + 
                                       i(subreddit_type,topic_10, ref = "General") + 
                                       i(subreddit_type,topic_11, ref = "General")+
                                       i(subreddit_type,topic_12, ref = "General") +
                                       brand_mention + word_count + post_is_self |post_month_num,
                                     data = data,cluster = ~post_id )
 summary(sentiment_model_interaction)

 #F-test to determine if all of the interaction terms are jointly significant
 #null is that they are not significant
 cat("F-TEST FOR SENTIMENT INTERACTION MODEL", "\n")
 wald(sentiment_model_interaction, keep = "subreddit_type")
 
 
 cat("ACCUSATION INTERACTION MODEL", "\n")
 # accusation regression
 accusation_model_interaction <- feglm(accusation_indicator ~ topic_1 + topic_2 + topic_4+
                                         topic_5 + topic_6 + topic_8 + topic_9 + topic_10 +
                                         topic_11 + topic_12 +i(subreddit_type, topic_1, ref = "General") +
                                         i(subreddit_type,topic_2, ref = "General")+
                                         i(subreddit_type, topic_4, ref = "General")+ 
                                         i(subreddit_type,topic_5, ref = "General") +
                                         i(subreddit_type,topic_6, ref = "General") + 
                                         i(subreddit_type,topic_8, ref = "General")+
                                         i(subreddit_type,topic_9, ref = "General") +
                                         i(subreddit_type, topic_10, ref = "General") +
                                         i(subreddit_type,topic_11, ref = "General")+
                                         i(subreddit_type, topic_12, ref = "General")+
                                         brand_mention + word_count + post_is_self|post_month_num,
                                       data = data, family = binomial(link = "logit"), cluster = ~post_id)
 summary(accusation_model_interaction)
 
 cat("F-TEST FOR ACCUSATION INTERACTION MODEL", "\n")
 wald(accusation_model_interaction, keep = "subreddit_type")
 
 etable(sentiment_model_interaction,accusation_model_interaction,tex=TRUE, file="interactions_sidebyside.tex")

 
 
##### ROBUSTNESS CHECK ON LAST 24 MONTHs WINDOW
month_max<- max(data$month_num)
data_24month<- data %>%filter (month_num >= month_max -23)

cat("Rows of data available in last 24 months:", nrow(data_24month),"\n")

cat("Sentiment model Robustness Check", "\n")
sentiment_robustness <- feols(vader_score ~ topic_1 + topic_2 + topic_4 + topic_5 + topic_6 +
                                topic_8 +topic_9 +topic_10+topic_11 + topic_12 + brand_mention + word_count +
                                post_is_self|subreddit + post_month_num,
                              data=data_24month,cluster=~post_id)
summary(sentiment_robustness)

cat("Accusation model Robustness check", "\n")
accusation_robustness<- feglm(accusation_indicator ~ topic_1 + topic_2 + topic_4 + topic_5 + topic_6 + 
                           topic_8 +topic_9 +topic_10+topic_11 + topic_12 + brand_mention + word_count +
                           post_is_self|subreddit + post_month_num,
                         data=data_24month,family=binomial(link = "logit"),cluster=~post_id)
summary(accusation_robustness)


### HEATMAP PART 
topic_variables <-c("topic_1","topic_2","topic_4","topic_5","topic_6","topic_8",
                    "topic_9","topic_10","topic_11","topic_12")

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
                 topic_11="(11) Ethical fashion and fast fashion critique",
                 topic_12="(12) Recycling and vegan materials"
                 )

heatmap_data<-data%>%group_by(subreddit) %>% summarise(across(all_of(topic_variables),mean), .groups = "drop")%>%
  pivot_longer(cols=all_of(topic_variables),names_to="topic",values_to="mean_proportion")%>%
  mutate(topic_label=topic_labels[topic])

heatmap <- ggplot(heatmap_data, aes(x=topic_label,y=subreddit,fill=mean_proportion))+
  geom_tile(colour="white",linewidth=0.5)+geom_text(aes(label=round(mean_proportion,2)),
                                                     size=2.8,colour="grey")+
  scale_fill_distiller(palette = "Blues",direction = 1, name = "Mean θ") +
  labs(title ="Average topic prevalence by subreddit",x = NULL, y = NULL) +
  theme_minimal(base_size =11) + theme( axis.text.x = element_text(angle = 40,hjust = 1, size = 9),
                                         axis.text.y= element_text(size= 9),
                                         panel.grid =element_blank(), plot.title = element_text(face = "bold"), 
                                         plot.subtitle = element_text(colour = "grey50", size = 9) )
  
print(heatmap)


###COEFFICENT MAP
sentiment_coefficients<-as.data.frame(coeftable(sentiment_model))
sentiment_coefficients$term<-rownames(sentiment_coefficients)
sentiment_coefficients$model<-"Sentiment"

accusation_coefficients<-as.data.frame(coeftable(accusation_model))
accusation_coefficients$term<-rownames(accusation_coefficients)
accusation_coefficients$model<-"Accusation"

columns_needed<-c("Estimate","Std. Error","term","model")
coefficnets_data <-rbind(sentiment_coefficients[,columns_needed],accusation_coefficients[,columns_needed]) %>%
  filter(grepl("^topic_",term))%>% 
  mutate( ci_low = Estimate-1.96 *`Std. Error`,ci_high = Estimate+ 1.96*`Std. Error`,
          significant = (ci_low >0 | ci_high <0), topic_label = topic_labels[term] )

ggplot(coefficnets_data,aes(x = Estimate,y = topic_label,colour= significant))+
  geom_vline(xintercept= 0, linetype = "dashed", colour = "grey50")+
  geom_errorbarh(aes(xmin =ci_low,xmax =ci_high),height=0.25) +
  geom_point(size = 2.5)+scale_colour_manual(values =c("TRUE"="#185FA5",
                                                          "FALSE"="grey60"),
                                               labels = c("TRUE" ="p < 0.05","FALSE"= "Not significant"),
                                               name = NULL) +facet_wrap(~ model, scales = "free_x")+
  labs(title="Effects of Topics on sentiment and greenwashing accusations",x =NULL,y=NULL)+
  theme_minimal(base_size=11)


### DESCRIPTIVE STATS
cat("SUMMARY STATISTICS", "\n")
cat("Total comments in cleaned dataset:",nrow(data),"\n")
cat("Total posts in cleaned dataset:",n_distinct(data$post_id),"\n")
cat("Unique Subreddits:",n_distinct(data$subreddit),"\n")
unique(data$subreddit)
cat("....time period check.....", "\n")
sort(unique(data$post_month_year))
cat("Time period: January 2022 to December 2024","\n")


# Summary table
cat("TABLE", "\n")
#install.packages("psych")
#install.packages("knitr")
library(psych)
library(knitr)

variables<-c("vader_score","accusation_indicator","word_count" ,"brand_mention",
             "fast_fashion_mention","premium_fashion_mention", "luxury_fashion_mention",
             "sustainable_fashion_mention")

descriptive_stats<-describe(data[,variables])[,c("n","mean","sd","min","median","max")]
kable(descriptive_stats,digits = 3)

cat("VADER", "\n")
vader_summary<- data %>% mutate(Sentiment_type= case_when(
  vader_score>0.05 ~ "Positive",
  vader_score< -0.05 ~ "Negative",
  TRUE~ "Neutral")) %>% count(Sentiment_type) %>% mutate(Percentage = round(n/sum(n)*100,1))
kable(vader_summary)


cat("SUBREDDIT BREAKDOWN", "\n")
subreddit_breakdown<- data%>% group_by(subreddit)%>% summarise(
  N_comments=n(),
  Accussation_rate=round(mean(accusation_indicator),3),
  mean_VADER=round(mean(vader_score),3),
  SD_VADER= round(sd(vader_score), 3),
  .groups = "drop")%>% arrange(desc(N_comments))
kable(subreddit_breakdown)
