---
name: debug
description: Agent-agnostic debugging for GitHub Copilot, Pi, OMP, Cline, OpenCode, Goose, and other coding agents across languages and repositories.
---

# Debug

Use this skill when a user reports an error, failing behavior, regression, broken test, or unexpected runtime result while working with any coding agent, IDE agent, terminal agent, or agent API.

The workflow is agent-agnostic. Adapt commands and interaction to the available surface—repository terminal, IDE tools, agent CLI, ACP/RPC bridge, or API—without assuming a particular agent vendor or authentication method.

## Workflow

1. Inspect the repository before changing code.
   - Read the relevant files, package metadata, configuration, and existing tests.
   - Check the working tree so unrelated user changes are preserved.
2. Reproduce the failure with the smallest relevant command or test.
   - Capture the exact error, input, environment assumptions, and affected path.
   - If reproduction is blocked by credentials, network, GUI state, or missing services, state that clearly and test the nearest safe layer.
3. Trace the failure to its root cause.
   - Follow the call path and data flow rather than patching only the visible symptom.
   - Distinguish code defects from configuration, dependency, environment, and provider failures.
4. Apply the smallest fix that matches the user’s request.
   - Preserve public behavior and unrelated changes.
   - Avoid weakening validation, hiding errors, or adding silent fallbacks unless they are intentional and explained.
   - Do not make destructive changes or rewrite history without explicit approval.
5. Verify the fix proportionally.
   - Run syntax checks, focused tests, and the original reproduction when possible.
   - Add or update a regression test when the project’s test structure supports it.
   - Check for adjacent failures introduced by the change.
6. Report the result clearly.
   - State the root cause, files changed, verification performed, and any remaining limitation.
   - If no code change was authorized, report the diagnosis without implementing a fix.

## Safety and scope

- Never expose secrets, tokens, credentials, or private user data in logs or responses; redact them when reporting errors.
- Treat network calls and external services as potentially unavailable; do not confuse a sandbox restriction with an application defect.
- Prefer repository-provided scripts and tests over invented commands.
- Keep fixes reversible and limited to the affected project unless the user explicitly expands scope.
