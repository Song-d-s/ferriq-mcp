# Changelog

## [0.1.0] - 2026-12-16

### Added

- First version: an MCP server with 12 tools in five groups (verify,
  simulate, hardware, tutor, unit-tests), and one skill per group.
- An evaluation set in `evals/`: 200 agent test cases with acceptance
  criteria, 158 of them with exact expected values, plus scripts to replay
  them against the server and to score an agent's runs.
- An agent harness in `evals/agent-harness/` that runs an assistant through
  the cases and grades its answers with an LLM judge.
- Releases publish to PyPI and the MCP Registry from a `v*` tag.
