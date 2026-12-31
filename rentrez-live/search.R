library(rentrez)
stopifnot(as.character(packageVersion("rentrez"))=="1.3.0")
stopifnot(!nzchar(Sys.getenv("ENTREZ_KEY")),!nzchar(Sys.getenv("GITHUB_TOKEN")))
cfg <- c(httr::use_proxy("172.29.40.2",port=8888),httr::timeout(75))
end <- as.Date(format(Sys.time(),tz="Asia/Taipei",format="%Y-%m-%d")); start <- end-6
period <- sprintf('("%s"[Date - Publication] : "%s"[Date - Publication])',format(start,"%Y/%m/%d"),format(end,"%Y/%m/%d"))
topics <- c(PA='("Hyperaldosteronism"[MeSH Terms] OR "primary aldosteronism"[Title/Abstract] OR "primary hyperaldosteronism"[Title/Abstract] OR "Conn syndrome"[Title/Abstract])',
 AKI='("Acute Kidney Injury"[MeSH Terms] OR "acute kidney injury"[Title/Abstract] OR "acute renal failure"[Title/Abstract])',
 SGLT2i='("Sodium-Glucose Transporter 2 Inhibitors"[MeSH Terms] OR SGLT2i[Title/Abstract] OR "SGLT2 inhibitor"[Title/Abstract] OR "SGLT2 inhibitors"[Title/Abstract] OR empagliflozin[Title/Abstract] OR dapagliflozin[Title/Abstract] OR canagliflozin[Title/Abstract] OR ertugliflozin[Title/Abstract])')
cap <- 100L
safe_call <- function(f) { for(i in seq_len(3)) { res <- tryCatch(f(),error=function(e)e); if(!inherits(res,"error")) return(res); if(i<3) Sys.sleep(2^i) }; stop("NCBI request failed after bounded retries: ",conditionMessage(res)) }
hits <- list(); counts <- list()
for(topic in names(topics)) {
 q <- paste(topics[[topic]],"AND",period)
 s <- safe_call(function()entrez_search(db="pubmed",term=q,retmax=cap,retmode="json",sort="pub date",config=cfg))
 stopifnot(length(s$count)==1,!is.na(s$count),s$count>=0)
 actual_ids <- as.character(unlist(s$ids)); stopifnot(all(grepl("^[0-9]+$",actual_ids)),length(actual_ids)==min(s$count,cap))
 counts[[topic]] <- data.frame(topic=topic,count=s$count,retrieved=length(actual_ids),truncated=s$count>cap,query=q,start=as.character(start),end=as.character(end))
 hits[[topic]] <- data.frame(topic=rep(topic,length(actual_ids)),pmid=actual_ids)
 message(topic,": ",s$count," hits; ",length(actual_ids)," retrieved")
}
count_table <- do.call(rbind,counts); rows <- do.call(rbind,hits)
write.csv(count_table,"/output/search_counts.csv",row.names=FALSE)
write.csv(rows,"/output/search_hits.csv",row.names=FALSE)
ids <- unique(rows$pmid)
extract_one <- function(rec,id) {
 field <- function(k) {v<-rec[[k]];if(is.null(v)||length(v)==0)return("");paste(as.character(v),collapse="; ")}
 authors<-rec$authors
 an<-if(is.data.frame(authors)&&"name"%in%names(authors)) authors$name else if(is.list(authors)) vapply(authors,function(a) if(is.list(a)&&!is.null(a$name)) as.character(a$name) else "",character(1)) else character()
 data.frame(pmid=id,topics=paste(unique(rows$topic[rows$pmid==id]),collapse=";"),title=field("title"),journal=field("fulljournalname"),pubdate=field("pubdate"),authors=paste(an,collapse="; "),url=paste0("https://pubmed.ncbi.nlm.nih.gov/",id,"/"),stringsAsFactors=FALSE)
}
out <- data.frame(pmid=character(),topics=character(),title=character(),journal=character(),pubdate=character(),authors=character(),url=character())
if(length(ids)) for(i in seq(1,length(ids),by=40)) {
 batch<-ids[i:min(i+39,length(ids))]
 sm<-safe_call(function()entrez_summary(db="pubmed",id=batch,always_return_list=TRUE,config=cfg))
 stopifnot(all(batch %in% names(sm)))
 out<-rbind(out,do.call(rbind,lapply(batch,function(id)extract_one(sm[[id]],id))))
}
stopifnot(nrow(out)==length(ids),anyDuplicated(out$pmid)==0L,all(nzchar(out$title)))
write.csv(out,"/output/pubmed_literature.csv",row.names=FALSE)
writeLines(c(paste("LIVE NCBI E-utilities via rentrez",packageVersion("rentrez")),paste("Taipei publication date range",start,end),paste("retrieved topic hits",nrow(rows),"unique PMIDs",nrow(out)),"No user credentials or private inputs. Public bibliographic metadata only.",capture.output(sessionInfo())),"/output/verification.txt")
cat(readLines("/output/verification.txt"),sep="\n")
