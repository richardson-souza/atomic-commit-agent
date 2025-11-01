from typing import List, TypedDict
import subprocess
from langgraph.graph import StateGraph, END
import os
from langchain_community.chat_models import ChatOllama

class GraphState(TypedDict):
    jira_id: str | None
    initial_staged_files: List[str]
    files_to_process: List[str]
    current_file: str | None
    commit_message: str | None
    commit_messages: List[str]
    current_branch: str
    error: str | None
    current_diff: str | None

ollama_model_name = os.getenv("OLLAMA_MODEL", "gemma:2b")
llm = ChatOllama(model=ollama_model_name)

def get_staged_files(state):
    """Gets the staged files."""
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", "--cached"],
            capture_output=True,
            text=True,
            check=True,
        )
        staged_files = [file for file in result.stdout.strip().split("\n") if file]
        if not staged_files:
            state["error"] = "No files staged for commit."
            return state
        state["initial_staged_files"] = staged_files
        state["files_to_process"] = list(staged_files)
    except subprocess.CalledProcessError as e:
        state["error"] = f"Failed to get staged files: {e.stderr}"
    return state

def unstage_all_files(state):
    """Unstages all files."""
    if state.get("error"):
        return state
    try:
        subprocess.run(["git", "reset", "HEAD", "--"], check=True)
    except subprocess.CalledProcessError as e:
        state["error"] = f"Failed to unstage files: {e.stderr}"
    return state

def prepare_next_file(state):
    """Prepares the next file for processing."""
    if state.get("error"):
        return state
    
    files = state["files_to_process"]
    if not files:
        return state
        
    current_file = files.pop(0)
    state["current_file"] = current_file
    state["files_to_process"] = files
    
    try:
        subprocess.run(["git", "add", current_file], check=True)
        result = subprocess.run(
            ["git", "diff", "--staged", current_file],
            capture_output=True,
            text=True,
            check=True,
        )
        state["current_diff"] = result.stdout
    except subprocess.CalledProcessError as e:
        state["error"] = f"Failed to prepare file {current_file}: {e.stderr}"
    return state

def generate_commit_message(state):
    """Generates a commit message using an LLM."""
    if state.get("error"):
        return state

    diff = state.get("current_diff")
    if not diff:
        state["commit_message"] = "chore: no changes detected"
        return state

    jira_id = state.get("jira_id")
    file_name = state.get("current_file")
    scope = jira_id if jira_id else file_name

    prompt = f"""
    Analyze the following code changes (git diff) and generate a concise and descriptive commit message.

    The commit message must follow the Conventional Commits specification.
    The format should be: <type>[{scope}]: <description>

    Allowed types are: feat, fix, chore, docs, style, refactor, perf, test.

    Based on the diff, determine the most appropriate type.

    Diff:
    ```diff
    {diff}
    ```

    Generated commit message:
    """

    try:
        response = llm.invoke(prompt)
        commit_message = response.content
        state["commit_message"] = commit_message
    except Exception as e:
        state["error"] = f"Failed to generate commit message from LLM: {e}"
    
    return state

def execute_commit(state):
    """Executes the commit."""
    if state.get("error"):
        return state
        
    commit_message = state.get("commit_message")
    if not commit_message:
        state["error"] = "Commit message is empty."
        return state
        
    try:
        subprocess.run(["git", "commit", "-m", commit_message], check=True, text=True)
        commit_messages = state.get("commit_messages", [])
        commit_messages.append(commit_message)
        state["commit_messages"] = commit_messages
    except subprocess.CalledProcessError as e:
        state["error"] = f"Failed to execute commit: {e.stderr}"
    return state

def get_current_branch(state):
    """Gets the current git branch."""
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True,
            text=True,
            check=True,
        )
        state["current_branch"] = result.stdout.strip()
    except subprocess.CalledProcessError as e:
        state["error"] = f"Failed to get current branch: {e.stderr}"
    return state

def should_continue(state):
    """Determines whether to continue processing files."""
    if state.get("error"):
        return "end"
    if state["files_to_process"]:
        return "continue"
    return "end"

workflow = StateGraph(GraphState)

workflow.add_node("get_staged_files", get_staged_files)
workflow.add_node("unstage_all_files", unstage_all_files)
workflow.add_node("prepare_next_file", prepare_next_file)
workflow.add_node("generate_commit_message", generate_commit_message)
workflow.add_node("execute_commit", execute_commit)
workflow.add_node("get_current_branch", get_current_branch)

workflow.set_entry_point("get_staged_files")
workflow.add_edge("get_staged_files", "unstage_all_files")

workflow.add_conditional_edges(
    "unstage_all_files",
    should_continue,
    {"continue": "prepare_next_file", "end": "get_current_branch"},
)
workflow.add_edge("prepare_next_file", "generate_commit_message")
workflow.add_edge("generate_commit_message", "execute_commit")
workflow.add_conditional_edges(
    "execute_commit",
    should_continue,
    {"continue": "prepare_next_file", "end": "get_current_branch"},
)
workflow.add_edge("get_current_branch", END)

app = workflow.compile()
