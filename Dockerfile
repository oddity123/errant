FROM python:3.11-slim

WORKDIR /app

# Aliyun Debian + PyPI (mainland China)
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

ENV PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
    PIP_TRUSTED_HOST=mirrors.aliyun.com

COPY pyproject.toml README.md LICENSE.md ./
COPY errant ./errant
COPY service ./service

RUN pip install --no-cache-dir . \
    && pip install --no-cache-dir -r service/requirements.txt \
    && pip install --no-cache-dir en-core-web-sm

EXPOSE 8000

CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8000"]
