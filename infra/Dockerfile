FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY apps ./apps
COPY packages ./packages
COPY configs ./configs

RUN pip install --no-cache-dir -e .

# Non-root runtime user
RUN useradd -m -u 10001 sideeye
USER sideeye

EXPOSE 8787
CMD ["sideeye", "--help"]
