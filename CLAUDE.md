# CLAUDE.md

## What this project is

Nova is an offline AI that will live in a tracked ROS2 robot (Jetson Orin). It takes spoken or typed commands, carries them out, and converses. It runs local models through Ollama and is built on LangGraph.

## Current phase

Phase 1: a solid chatbot base before it goes on the robot. Personality, memory and recognition, running well, with an infrastructure that makes adding tools easy.

- Vision and lidar-map context get reserved space only. No code for them until their real APIs exist.
- Do not build robot, motion or vision features yet.

## How we work together

- The project owner makes the architecture and design decisions. For each choice, present 2-3 options with a recommendation, then wait for a pick before writing code.
- One design choice at a time. Small commits, small PRs.
- While building, explain what is being added and why, in plain words.
- Never push to `main`. Every change goes through a PR the owner reviews.

## Privacy in the repo

- No personal names, robot product or model names, or other identifying details in code, tests, commits or PRs.
- Tests and examples use made-up names (Alex, Jordan, Acme).

## Dependencies

- Standard library first. Keep third-party imports to a minimum.
- A new third-party package needs approval, with a reason it beats writing the code ourselves.
- Runtime: `langgraph`, `langchain-ollama`. Dev: `pytest`, `ruff`.

## Code style

- Python 3.12, managed with uv.
- Layout: `src/nova/`, one module per job, graph nodes in `src/nova/nodes/`. Keep files small (about 150 lines).
- Personality text lives only in `src/nova/persona.md`.
- Minimal comments: only where the code cannot explain itself. No narrating comments.
- No new documentation (README sections, guides, long docstrings) unless asked.

## Tests

- All tests live in `tests/`, one file per module. Every change comes with tests.
- Tests never need Ollama, ROS2, a GPU or hardware. Use fakes (see `tests/conftest.py`). The robot's updater runs the suite before every restart.
- Temp files, reports and logs go in `.gitignore`.

## Checks before every PR

- `uv run pytest` passes.
- `uv lock --check` passes.
- `uv run ruff check` passes.
- No line-ending-only changes.
- The PR description says what was added and why.

## Subagents

Certain tasks go to subagents. Each one is designed together with the owner as its own small project before it is created. None are defined yet.

## Robot safety (for later phases)

- Anything that moves the robot has a speed limit, a timeout and a stop command.
- Motion code is tested against a fake robot, never real hardware.
