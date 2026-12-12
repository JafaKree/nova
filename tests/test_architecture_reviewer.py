from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / ".claude" / "agents" / "architecture-reviewer.md"
WORKFLOW = ROOT / ".github" / "workflows" / "claude-code-review.yml"


def front_matter(text):
    head, sep, _ = text.removeprefix("---\n").partition("\n---\n")
    assert text.startswith("---\n") and sep, "agent file needs a --- front matter block"
    return dict(line.split(": ", 1) for line in head.splitlines())


def test_agent_file_has_name_and_description():
    meta = front_matter(AGENT.read_text(encoding="utf-8"))
    assert meta["name"] == "architecture-reviewer"
    assert meta["description"]


def test_agent_defers_to_claude_md():
    assert "CLAUDE.md" in AGENT.read_text(encoding="utf-8")


def test_review_workflow_runs_the_agent_file():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "architecture-review:" in workflow
    assert ".claude/agents/architecture-reviewer.md" in workflow
