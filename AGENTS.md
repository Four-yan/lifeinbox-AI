## Code changes

For any code change, first read and follow `docs/ai-workflows/code-change-workflow.md`.

Required behavior:
- Define the intended behavior and success criteria before editing.
- Use TDD where practical: write or update a failing test first, then implement the smallest fix.
- Verify with targeted tests, full relevant tests, lint/typecheck/build, and manual checks when the UI or app flow changes.
- Review `git diff` for scope, secrets, and unrelated files before committing.
- Commit and push only after validation, then monitor CI/deployment when applicable.
