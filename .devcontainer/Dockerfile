FROM python:3.12-bookworm

# Create dev user
RUN groupadd -g 1000 dev 2>/dev/null || true && \
    usermod -aG dev node 2>/dev/null || true

# Node.js for frontend + build tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    nodejs \
    npm \
    openssh-server \
    && rm -rf /var/lib/apt/lists/*

# SSH config
RUN echo "PermitRootLogin no" >> /etc/ssh/sshd_config && \
    echo "PasswordAuthentication no" >> /etc/ssh/sshd_config && \
    mkdir /var/run/sshd

# Python deps for backend
WORKDIR /workspace

# Obsidian CLI
RUN npm install -g obsidian-cli || true

WORKDIR /workspace