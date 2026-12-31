# Disposable, official Ubuntu base. No credentials or project data inside.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl fonts-dejavu-core r-base-core r-cran-cli r-cran-dplyr \
    r-cran-openssl r-cran-r6 r-cran-ragg r-cran-rlang r-cran-tidyr \
    r-cran-uuid r-cran-xml2 r-cran-zip r-cran-survival \
    && rm -rf /var/lib/apt/lists/*
RUN curl --fail --silent --show-error --location --proto '=https' \
    https://cran.r-project.org/src/contrib/officer_0.7.9.tar.gz -o /tmp/officer.tar.gz \
    && echo 'aa7111c91547dc51056c665c74e8e0ec213b8696ef8c5092b17905be42bb2e42  /tmp/officer.tar.gz' | sha256sum --check - \
    && R CMD INSTALL /tmp/officer.tar.gz \
    && rm /tmp/officer.tar.gz
ENV HOME=/tmp R_LIBS_USER=/tmp/R-library
