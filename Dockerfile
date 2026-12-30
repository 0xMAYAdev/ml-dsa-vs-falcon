FROM python:3.12.8-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential cmake ninja-build libssl-dev git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
COPY requirements.lock requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.lock

ENV PYOQS_VERSION=0.17.0
RUN python -c "import oqs; assert oqs.oqs_version() == '0.17.0'"

COPY . .
CMD ["python", "demo.py"]
