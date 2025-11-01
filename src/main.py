import typer
from typing_extensions import Annotated
from .agent import app

cli = typer.Typer()

@cli.command()
def main(jira_task: Annotated[str, typer.Argument(help="The JIRA task ID (optional).")] = None):
    """
    Creates atomic commits for each file in the staging area.
    """
    print("🚀 Starting the atomic commit agent...")
    
    initial_state = {"jira_id": jira_task, "commit_messages": []}
    
    # Invoke the LangGraph agent
    final_state = app.invoke(initial_state)
    
    print("\n--- Execution Summary ---")
    if final_state.get("error"):
        print(f"❌ Error: {final_state['error']}")
        raise typer.Exit(code=1)
        
    if not final_state.get("commit_messages"):
        print("✅ No files to commit.")
    else:
        print("📝 Commits created:")
        for msg in final_state["commit_messages"]:
            print(f"  - {msg.splitlines()[0]}")
    
    branch = final_state.get("current_branch")
    if branch:
        print(f"\n✅ Process completed on branch '{branch}'.")
        print("👉 Suggestion: To push your changes, run:")
        print(f"   git push origin {branch}")

if __name__ == "__main__":
    cli()
