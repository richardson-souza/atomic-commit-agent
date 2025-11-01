# Use a Python base image
ARG OLLAMA_MODEL="gemma:2b"
FROM python:3.13-slim

# Set the working directory
WORKDIR /app

# Install Git and other utilities
RUN apt-get update && apt-get install -y git curl psmisc && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Copy the dependency files and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code
COPY ./src ./src

# Download the Ollama model during the image build
RUN ollama serve & sleep 10 && ollama pull ${OLLAMA_MODEL} && killall ollama
ENV OLLAMA_MODEL=${OLLAMA_MODEL}

# Entrypoint command that starts Ollama in the background and then runs the CLI
ENTRYPOINT ["/bin/bash", "-c", "git config --global user.name \"${GIT_COMMITTER_NAME}\" && git config --global user.email \"${GIT_COMMITTER_EMAIL}\" && git config --global --add safe.directory /workspace && ollama serve & sleep 2 && python -u -m src.main $1", "bash"]
