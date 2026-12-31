# All IDs and records are synthetic; they must not be interpreted as real papers.
library(rentrez)
stopifnot(as.character(packageVersion("rentrez")) == "1.3.0")
stopifnot(!nzchar(Sys.getenv("ENTREZ_KEY")), !nzchar(Sys.getenv("GITHUB_TOKEN")))
main <- function() {
  # Replace only the internal network transport in this isolated R process.
  # Actual installed package search, response parsing, summary, fetch and
  # PubMed XML parser remain unchanged. No real API is called.
  ns <- asNamespace("rentrez")
  original <- get("make_entrez_query", envir=ns)
  replace_transport <- function(fn) {
    unlockBinding("make_entrez_query",ns)
    assign("make_entrez_query",fn,envir=ns)
    lockBinding("make_entrez_query",ns)
  }
  on.exit(replace_transport(original),add=TRUE)
  ids <- c("99000001","99000002","99000003","99000004")
  topics <- c("PA","AKI","SGLT2i")
  sets <- list(PA=ids[c(1,2)],AKI=ids[c(2,3)],SGLT2i=ids[c(3,4)])
  titles <- setNames(paste("SIMULATED article",1:4),ids)
  abstracts <- setNames(paste("Synthetic abstract",1:4,"for offline workflow testing only."),ids)
  calls <- character()
  mock <- function(util, config=NULL, ...) {
    args <- list(...)
    stopifnot(identical(args$db,"pubmed"))
    calls <<- c(calls,util)
    if (identical(util,"esearch")) {
      if (identical(args$term,"INVALID_FIXTURE")) return('{"esearchresult":{"ERROR":"Synthetic bad query"}}')
      k <- names(sets)[vapply(names(sets),function(x) startsWith(args$term,x),logical(1))]
      stopifnot(length(k)==1)
      selected <- sets[[k]]
      return(as.character(jsonlite::toJSON(list(esearchresult=list(
        count=as.character(length(selected)),retmax=as.character(length(selected)),
        idlist=selected,querytranslation=args$term)),auto_unbox=TRUE)))
    }
    requested <- as.character(args$id)
    stopifnot(length(requested)>0,all(requested %in% ids))
    if (identical(util,"esummary")) {
      items <- lapply(requested,function(id) list(uid=id,title=unname(titles[id]),
        fulljournalname="Synthetic Journal",pubdate="2026 Dec",authors=list(list(name="Example A"))))
      names(items) <- requested
      return(as.character(jsonlite::toJSON(list(result=c(list(uids=requested),items)),auto_unbox=TRUE)))
    }
    if (identical(util,"efetch")) {
      articles <- vapply(requested,function(id) paste0(
        "<PubmedArticle><MedlineCitation><PMID>",id,"</PMID><Article>",
        "<Journal><JournalIssue><Volume>1</Volume><Issue>1</Issue><PubDate><Year>2026</Year></PubDate></JournalIssue><Title>Synthetic Journal</Title></Journal>",
        "<ArticleTitle>",titles[id],"</ArticleTitle><Pagination><MedlinePgn>1-2</MedlinePgn></Pagination>",
        "<Abstract><AbstractText>",abstracts[id],"</AbstractText></Abstract>",
        "<AuthorList><Author><LastName>Example</LastName><ForeName>A</ForeName></Author></AuthorList>",
        "</Article></MedlineCitation><PubmedData><ArticleIdList>",
        "<ArticleId IdType='pubmed'>",id,"</ArticleId></ArticleIdList></PubmedData></PubmedArticle>"),character(1))
      return(paste0("<PubmedArticleSet>",paste(articles,collapse=""),"</PubmedArticleSet>"))
    }
    stop("Unexpected mock endpoint ",util)
  }
  replace_transport(mock)
  # Test 1: actual rentrez search handles distinct queries and parses a mock JSON response.
  terms <- c("PA primary aldosteronism","AKI acute kidney injury","SGLT2i sodium glucose cotransporter 2 inhibitors")
  searches <- lapply(terms,function(q) entrez_search(db="pubmed",term=q,retmode="json",retmax=10))
  stopifnot(all(vapply(searches,inherits,logical(1),"esearch")))
  stopifnot(all(vapply(searches,function(x) x$count==2L,logical(1))))
  stopifnot(all(vapply(seq_along(searches),function(i) identical(unname(searches[[i]]$ids),sets[[i]]),logical(1))))
  bad <- tryCatch(entrez_search(db="pubmed",term="INVALID_FIXTURE",retmode="json"),error=function(e)e)
  stopifnot(inherits(bad,"error"),grepl("Synthetic bad query",conditionMessage(bad),fixed=TRUE))
  search_rows <- do.call(rbind,lapply(seq_along(searches),function(i)
    data.frame(topic=topics[i],query=terms[i],simulated_pmid=searches[[i]]$ids,stringsAsFactors=FALSE)))
  message("PASS 1: three mock search queries parsed; six search hits; error handling verified")
  # Test 2: actual rentrez summary and full-record parsing.
  unique_ids <- unique(search_rows$simulated_pmid)
  sm <- entrez_summary(db="pubmed",id=unique_ids,always_return_list=TRUE)
  extracted <- extract_from_esummary(sm,"title")
  stopifnot(length(extracted)==4L,identical(unname(extracted),unname(titles[unique_ids])))
  raw_xml <- entrez_fetch(db="pubmed",id=unique_ids,rettype="xml")
  records <- parse_pubmed_xml(raw_xml)
  stopifnot(length(records)==4L)
  table <- do.call(rbind,lapply(records,function(r) data.frame(
    simulated_pmid=r$pmid,title=r$title,authors=paste(r$authors,collapse="; "),
    journal=r$journal,year=r$year,abstract=paste(r$abstract,collapse=" "),
    data_status="SIMULATED_NOT_REAL_PUBLICATION",stringsAsFactors=FALSE)))
  stopifnot(identical(table$simulated_pmid,unique_ids),
            identical(table$title,unname(titles[unique_ids])),
            identical(table$abstract,unname(abstracts[unique_ids])),
            all(table$journal=="Synthetic Journal"),all(table$authors=="Example, A"))
  message("PASS 2: four mock summaries and full XML records parsed; metadata verified")
  # Test 3: deduplicate PMID and export an auditable CSV with provenance.
  table$topics <- vapply(table$simulated_pmid,function(id)
    paste(unique(search_rows$topic[search_rows$simulated_pmid==id]),collapse=";"),character(1))
  write.csv(search_rows,"/output/mock_search_hits.csv",row.names=FALSE)
  write.csv(table,"/output/mock_deduplicated_literature.csv",row.names=FALSE)
  chk <- read.csv("/output/mock_deduplicated_literature.csv",colClasses="character",check.names=FALSE)
  stopifnot(nrow(search_rows)==6L,nrow(chk)==4L,anyDuplicated(chk$simulated_pmid)==0L,
            identical(chk$simulated_pmid,unique_ids),all(chk$data_status=="SIMULATED_NOT_REAL_PUBLICATION"))
  stopifnot(sum(calls=="esearch")==4L,sum(calls=="esummary")==1L,sum(calls=="efetch")==1L)
  message("PASS 3: six mock search hits deduplicated to four records; CSV round-trip passed")
  writeLines(c("OFFLINE MOCK TEST ONLY: no PubMed/NCBI API calls, no actual papers",
    "PASS 1: rentrez search JSON parsing and error response handling",
    "PASS 2: rentrez summary and PubMed XML metadata parsing",
    "PASS 3: custom PMID deduplication and CSV export (6 -> 4)",
    capture.output(sessionInfo())),"/output/verification.txt")
  cat(readLines("/output/verification.txt"),sep="\n")
}
main()
