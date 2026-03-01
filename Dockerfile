FROM python:3.11-slim

# Install git (required for clone/push mirror)
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create logs directory
RUN mkdir -p /app/logs

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
# docker run -d --rm -it -p 8000:8000 -v ./:/app python:3.11-slim bash
# pip install -r requirements.txt
# apt update
# apt install -y git
# uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# docker run -d -p 4433:443 -p 8111:80 -p 2222:22 --name gitlab --restart always --shm-size 256m gitlab/gitlab-ee:16.5.3-ee.0