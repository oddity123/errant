FROM python:3.11-slim

WORKDIR /app

# Use Aliyun Debian mirrors (mainland China)
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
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
