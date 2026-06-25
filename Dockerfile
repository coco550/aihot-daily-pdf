FROM python:3.11-slim

LABEL org.opencontainers.image.title="AI HOT Daily PDF"
LABEL org.opencontainers.image.description="Daily AI news PDF generator for the Chinese AI community"
LABEL org.opencontainers.image.licenses="MIT"

# 安装中文字体
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        fonts-noto-cjk \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY aihot_daily/ aihot_daily/

# 输出目录挂载点
VOLUME ["/app/output"]

ENV AIHOT_OUTPUT_DIR=/app/output
ENV AIHOT_SCHEDULE_HOUR=9
ENV AIHOT_SCHEDULE_MINUTE=3

# 默认守护模式
CMD ["python", "-m", "aihot_daily", "--daemon"]
