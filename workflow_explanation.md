### The `atomic-commit-agent` Execution Flow

The process can be divided into four main stages:
1.  **Building the Docker Image:** How to build the image with a specific Ollama model.
2.  **Docker Container Execution:** What happens when you run `docker run`.
3.  **Environment Initialization (`ENTRYPOINT`):** The commands that prepare the environment inside the container.
4.  **Python Agent Execution:** The logical flow of the agent that creates the commits.

---

#### 1. Building the Docker Image

You can build the Docker image with a specific Ollama model by using the `--build-arg` flag. The `OLLAMA_MODEL` build argument allows you to specify which model to download and include in the image.

For example, to build the image with the `llama2` model, you would run:

```bash
docker build --build-arg OLLAMA_MODEL=llama2 -t atomic-commit-agent .
```

If you don't provide the build argument, it will default to `gemma:2b`.

---

#### 2. Docker Container Execution

When you run the command:

```bash
docker run --rm -it \
  -v "$(pwd):/workspace" \
  -w "/workspace" \
  -e "PYTHONPATH=/app" \
  -e "GIT_COMMITTER_NAME=..." \
  -e "GIT_COMMITTER_EMAIL=..." \
  -v "/var/run/docker.sock:/var/run/docker.sock" \
  atomic-commit-agent PTFMD-4130
```

The following actions occur:

*   **`docker run --rm -it ... atomic-commit-agent`**: Starts a new container from the `atomic-commit-agent` image.
    *   `--rm`: The container will be automatically removed when it is stopped.
    *   `-it`: Allows for an interactive terminal session.
*   **`-v "$(pwd):/workspace"`**: Mounts your current project directory (the host) into the `/workspace` directory inside the container. This is how the agent gains access to your Git repository.
*   **`-w "/workspace"`**: Sets `/workspace` as the default working directory. Any command executed from now on (like `git`) will happen inside your project.
*   **`-e "PYTHONPATH=/app"`**: Creates a `PYTHONPATH` environment variable that points to `/app`. The agent's source code is in `/app` (copied during the image build), and this variable ensures that Python can find it.
*   **`-e "GIT_COMMITTER_NAME=..."` and `-e "GIT_COMMITTER_EMAIL=..."`**: Defines the environment variables with your name and email, which will be used to set the authorship of the commits.
*   **`PTFMD-4130`**: This is the argument passed to the agent. In this case, the Jira task ID.

---

#### 3. Environment Initialization (`ENTRYPOINT`)

As soon as the container starts, it executes the command defined in the `ENTRYPOINT` of the `Dockerfile`:

```bash
/bin/bash -c "git config ... && ollama serve & ... && python -u -m src.main $1" bash
```

This command executes a sequence of initialization tasks:

1.  **`git config --global user.name ...` and `... user.email ...`**: Configures Git inside the container with the name and email you passed through the environment variables.
2.  **`git config --global --add safe.directory /workspace`**: Informs Git that the `/workspace` directory (your project) is safe, resolving the "dubious ownership" error.
3.  **`ollama serve &`**: Starts the Ollama server in the background (`&`). This is necessary so that the agent can use the language model to generate commit messages.
4.  **`sleep 2`**: Pauses for 2 seconds to give the Ollama server time to initialize completely.
5.  **`python -u -m src.main $1`**: Executes the main script of the agent.
    *   `-m src.main`: Executes the `main` module inside the `src` package.
    *   `$1`: Passes the first argument of the `docker run` command (`PTFMD-4130`) to the Python script.

---

#### 4. Python Agent Execution (`main.py` and `agent.py`)

Now, control is with the Python application, which uses the `langgraph` library to orchestrate the workflow.

1.  **`agent.py` - Model Initialization**:
    *   The agent reads the `OLLAMA_MODEL` environment variable to determine which Ollama model to use.
    *   It instantiates the `ChatOllama` class with the specified model name.

2.  **`main.py` - Argument Reception**:
    *   The `typer` library receives the `PTFMD-4130` argument and stores it in the `jira_task` variable.
    *   An initial state is created: `initial_state = {"jira_id": "PTFMD-4130", "commit_messages": []}`.
    *   `app.invoke(initial_state)` starts the `langgraph` workflow.

3.  **`agent.py` - The `langgraph` Workflow**:
    `langgraph` executes a sequence of nodes (functions) to process the files:

    *   **`get_staged_files`**: Executes `git diff --name-only --cached` to get the list of all files you have prepared for the commit (staged files).
    *   **`unstage_all_files`**: Executes `git reset HEAD --` to unstage all files. This is done so that the agent can commit one file at a time, creating truly atomic commits.
    *   **Start of the Loop (`should_continue`)**: The agent checks if there are still files in the list to process.
        *   **`prepare_next_file`**: Takes the first file from the list, adds it back to the staging area with `git add <file>`, and gets the specific `diff` for that file.
        *   **`generate_commit_message`**: Creates the commit message by calling the Ollama model with the diff and a prompt with instructions.
        *   **`execute_commit`**: Executes `git commit -m "<generated_message>"`, creating the commit for the file.
    *   **Continuation of the Loop**: The agent repeats the process for the next file.
    *   **End of the Loop**: When there are no more files to process, the flow proceeds to the end.
    *   **`get_current_branch`**: Executes `git branch --show-current` to get the name of the current branch.

4.  **`main.py` - Finalization**:
    *   `main.py` receives the final state from `langgraph`.
    *   It prints the execution summary, including the list of created commits and the current branch, along with the suggestion for the `git push` command.

And so the cycle is completed, resulting in an atomic and intelligently generated commit for each file that was originally in your staging area.
