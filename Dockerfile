FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y curl git && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Node.js 20 LTS and npm
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Serverless Framework and plugins
RUN npm install -g serverless@3.33.0 && \
    npm install -g serverless-python-requirements@6.0.0 \
                   serverless-deployment-bucket

WORKDIR /workspace

# Install Python dependencies — prod first, then dev tools
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .
