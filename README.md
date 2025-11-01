# Atomic Commit Agent

## Overview

The Atomic Commit Agent is a Dockerized Python application that automates the process of creating atomic commits. It takes all staged files in a Git repository, unstages them, and then creates a separate commit for each file. The agent uses a Large Language Model (LLM) powered by Ollama to generate intelligent and descriptive commit messages based on the content of the changes (the diff).

## Features

*   **Atomic Commits:** Creates a separate commit for each staged file.
*   **Intelligent Commit Messages:** Uses an LLM to generate commit messages based on the diff of the changes.
*   **Conventional Commits:** The generated commit messages follow the Conventional Commits specification.
*   **Jira Integration:** Can include a Jira task ID in the commit message scope.
*   **Dockerized:** Runs in a containerized environment for portability and ease of use.
*   **Customizable Model:** The Ollama model can be specified at build time.

## Getting Started

### Prerequisites

*   Docker must be installed and running on your system.

### Building the Image

You can build the Docker image with a specific Ollama model by using the `--build-arg` flag. The `OLLAMA_MODEL` build argument allows you to specify which model to download and include in the image.

For example, to build the image with the `llama2` model, you would run:

```bash
docker build --build-arg OLLAMA_MODEL=llama2 -t atomic-commit-agent .
```

If you don't provide the build argument, it will default to `gemma:2b`.

### Running the Agent

To run the agent, execute the following command from the root of your Git repository:

```bash
docker run --rm -it \
  -v "$(pwd):/workspace" \
  -w "/workspace" \
  -e "PYTHONPATH=/app" \
  -e "GIT_COMMITTER_NAME=<Your Name>" \
  -e "GIT_COMMITTER_EMAIL=<your@email.com>" \
  -v "/var/run/docker.sock:/var/run/docker.sock" \
  atomic-commit-agent <JIRA_TASK_ID>
```

**Arguments:**

*   **`GIT_COMMITTER_NAME`**: Your name to be used in the git commit.
*   **`GIT_COMMITTER_EMAIL`**: Your email to be used in the git commit.
*   **`JIRA_TASK_ID`** (optional): The Jira task ID to be included in the commit message scope.

## Workflow

For a detailed explanation of the agent's workflow, please see the [workflow_explanation.md](workflow_explanation.md) file.

## Changelog

*   **Intelligent Commit Messages:** The agent now uses an LLM (Ollama) to generate commit messages based on the diff of the changes.
*   **Parameterized Ollama Model:** The Ollama model can now be specified at build time using a Docker build argument.
*   **Codebase Internationalization:** All comments, docstrings, and user-facing strings have been translated to English.
*   **Virtual Environment:** A Python virtual environment (`venv`) has been set up for local development.
*   **Bug Fixes:**
    *   Fixed various issues related to Docker, Git, and the Python environment.
    *   Resolved `ollama: command not found` error.
    *   Fixed `ImportError` for relative imports.
    *   Resolved `fatal: not a git repository` error.
    *   Fixed `fatal: detected dubious ownership` error.
    *   Resolved `Author identity unknown` error.
*   **Documentation:**
    *   Created a detailed workflow explanation document.
    *   Created this `README.md` file.
