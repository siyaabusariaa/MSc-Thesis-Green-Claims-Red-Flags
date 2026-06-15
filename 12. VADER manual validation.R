library(dplyr)

### RANDOMLY SAMPLING 200 COMMENTS TO MANUALLY LABEL
MASTER_df<-read.csv("data/masterdataset_features.csv",stringsAsFactors=FALSE)

set.seed(1)
sample_df<-MASTER_df[sample(nrow(MASTER_df), 200), c("body","vader_score")]

sample_df$vader_label<-ifelse(sample_df$vader_score > 0.05,"positive",
                              ifelse(sample_df$vader_score < -0.05, "negative",
                                     "neutral"))
sample_df$manual_label<- ""

write.csv(sample_df,"data/vader_manual_validation.csv", row.names = FALSE)