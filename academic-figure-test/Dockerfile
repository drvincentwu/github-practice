FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/mpl HOME=/tmp OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir --only-binary=:all: --index-url https://pypi.org/simple numpy==2.2.6 pandas==2.2.3 matplotlib==3.10.3 scipy==1.15.3 scikit-learn==1.6.1 Pillow==11.3.0 pypdf==5.6.0 contourpy==1.3.2 cycler==0.12.1 fonttools==4.58.5 kiwisolver==1.4.8 packaging==25.0 pyparsing==3.2.3 python-dateutil==2.9.0.post0 six==1.17.0 pytz==2025.2 tzdata==2025.2 joblib==1.5.1 threadpoolctl==3.6.0
RUN python -m pip check
COPY reviewed/ /opt/academic/
RUN cd /opt/academic && sha256sum -c SHA256SUMS
USER 65532:65532
WORKDIR /tmp
