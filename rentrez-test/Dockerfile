FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl r-base-core r-cran-xml r-cran-httr r-cran-jsonlite \
    && rm -rf /var/lib/apt/lists/*
RUN curl --fail --silent --show-error --location --proto '=https' \
    https://cran.r-project.org/src/contrib/rentrez_1.3.0.tar.gz -o /tmp/rentrez.tar.gz \
    && echo '63bc6c2b78c579ed46e1fdaff243c818e40acee37786b78da2199310f657c53e  /tmp/rentrez.tar.gz' | sha256sum --check - \
    && R CMD INSTALL /tmp/rentrez.tar.gz && rm /tmp/rentrez.tar.gz
ENV HOME=/tmp R_LIBS_USER=/tmp/R-library
