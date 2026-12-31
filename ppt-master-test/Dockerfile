FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY ppt-master-skill-v8.5.1.zip /tmp/release.zip
RUN python -c "import hashlib; assert hashlib.sha256(open('/tmp/release.zip','rb').read()).hexdigest() == '7f76df479a2bbadd2e003c0d2aded9553e5576b59ab076be81bc1c382d9055c2'"
RUN python -c "import zipfile,pathlib,stat; z=zipfile.ZipFile('/tmp/release.zip'); assert sum(i.file_size for i in z.infolist()) < 300000000; assert all(not pathlib.PurePosixPath(i.filename).is_absolute() and '..' not in pathlib.PurePosixPath(i.filename).parts and not stat.S_ISLNK(i.external_attr >> 16) for i in z.infolist()); z.extractall('/opt/release')" && rm /tmp/release.zip
RUN apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk fontconfig libreoffice-impress poppler-utils && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir --only-binary=:all: --index-url https://pypi.org/simple \
    python-pptx==1.0.2 XlsxWriter==3.2.5 skia-pathops==0.9.2 uharfbuzz==0.50.0 Pillow==11.3.0 numpy==2.2.6 PyYAML==6.0.2 lxml==5.4.0 typing-extensions==4.14.1 fonttools==4.58.5
RUN python -m pip check
USER 65532:65532
WORKDIR /tmp
