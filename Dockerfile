FROM python:3.11-slim

WORKDIR /app

# Faster apt in mainland China (Aliyun by default). Other mirrors:
#   docker build --build-arg DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn -t errant-service:latest .
#   docker build --build-arg DEBIAN_MIRROR=https://mirrors.ustc.edu.cn -t errant-service:latest .
# Official Debian (outside China):
#   docker build --build-arg DEBIAN_MIRROR=http://deb.debian.org -t errant-service:latest .
ARG DEBIAN_MIRROR=https://mirrors.aliyun.com
RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
      sed -i \
        -e "s|https://deb.debian.org|${DEBIAN_MIRROR}|g" \
        -e "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" \
        -e "s|https://security.debian.org/debian-security|${DEBIAN_MIRROR}/debian-security|g" \
        -e "s|http://security.debian.org/debian-security|${DEBIAN_MIRROR}/debian-security|g" \
        /etc/apt/sources.list.d/debian.sources; \
    fi; \
    if [ -f /etc/apt/sources.list ]; then \
      sed -i \
        -e "s|https://deb.debian.org|${DEBIAN_MIRROR}|g" \
        -e "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" \
        /etc/apt/sources.list; \
    fi; \
    apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE.md ./
COPY errant ./errant
COPY service ./service

RUN pip install --no-cache-dir -U pip setuptools wheel \
    && pip install --no-cache-dir . \
    && pip install --no-cache-dir -r service/requirements.txt \
    && python -m spacy download en_core_web_sm

EXPOSE 8000

CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8000"]
