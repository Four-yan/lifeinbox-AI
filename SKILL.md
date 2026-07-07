# Code Change Workflow

## Purpose
Use this skill whenever you are going to change code, tests, configuration, deployment files, or documentation that ships with code.

The goal is to keep every change:
- clearly scoped
- testable
- reviewable
- safe to commit and push

## Core Rule
Do not jump straight into code.

First define the intended behavior and success criteria. Then verify the change with tests and/or manual checks. Review the diff before committing. Push only after validation.

## When to Use
Use this skill for:
- bug fixes
- new features
- UI or UX behavior changes
- refactors
- test updates
- build or deployment changes
- dependency updates
- code-adjacent documentation changes

Do not use this skill for:
- read-only investigation
- pure explanation tasks
- one-off analysis with no code edits

If a task begins as investigation and later requires a fix, switch into this workflow before editing.

## Required Workflow

### 1. Understand the Request
Before editing:
- restate the bug, feature, or desired behavior
- identify the affected flow, API, component, or file set
- inspect the relevant files and current behavior
- verify the active repository and branch
- check the working tree state

Useful commands:

```bash
git status --short
git branch --show-current
git log -1 --oneline --decorate
```

For a bug, write the problem in this form:

```txt
When <trigger> happens, <actual behavior> occurs. Expected behavior is <desired behavior>.
```

### 2. Define Success Criteria
Before implementation, define:
- expected visible behavior
- edge cases
- tests to add or update
- manual test steps
- lint, typecheck, and build expectations
- explicit non-goals

For UI changes, use a checklist like:

```txt
1. Start localhost.
2. Open the affected page.
3. Perform the exact user action.
4. Confirm the expected result.
5. Confirm the old incorrect behavior is gone.
6. Check browser console for relevant errors.
```

### 3. Create a Task Plan
For non-trivial changes, keep a short ordered plan:

```txt
1. inspect current behavior
2. write failing test
3. implement minimal fix
4. run targeted tests
5. run broader validation
6. manual test
7. review diff
8. commit and push
9. monitor CI
```

Only one item should be actively in progress at a time.

### 4. Use TDD When Practical
Prefer Red-Green-Refactor:

1. write the test first
2. run it and confirm it fails for the expected reason
3. implement the smallest fix
4. rerun the test and confirm it passes
5. refactor only after green

If TDD is not practical, state why clearly. Valid examples:
- copy-only change
- generated file update
- external configuration that requires manual verification
- documentation-only change with no executable behavior

### 5. Implement Minimally
When coding:
- make the smallest safe change
- avoid unrelated refactors
- avoid touching unrelated files
- keep behavior isolated and reviewable
- do not silently change behavior outside scope
- do not expose secrets or print environment values

### 6. Verify in Layers
Verify from narrow to broad.

Start with the smallest relevant tests:

```bash
npm run test:run -- path/to/test
pytest path/to/test.py::test_name -q
```

Then run the broader relevant suite:

```bash
npm run test:run
pytest tests/ -q
```

Then run project checks:

```bash
npm run lint
npm run typecheck
npm run build
```

If full validation fails because of unrelated pre-existing issues:
- run the most relevant targeted checks
- separate changed-file results from repo-wide failures
- report unrelated failures explicitly

### 7. Manually Test UI or App Flows
For UI, browser, or app-flow changes:
- start the app locally
- exercise the exact changed flow
- verify the expected result
- verify the old broken behavior no longer appears
- check browser console for relevant errors

Do not claim a visual or behavior fix is verified unless the rendered UI or flow was actually exercised.

### 8. Review Before Commit
Before committing:

```bash
git diff
git status --short
```

Check that:
- only intended files are changed
- no secrets or debug logs were added
- tests cover behavior, not implementation trivia
- edge cases are handled
- no obvious regression was introduced

For meaningful changes, perform an independent review pass if possible.

### 9. Commit Cleanly
Stage only intended files:

```bash
git add <files>
```

Use a clear conventional commit message:

```txt
fix: correct saved resume reload state
feat: add profile resume continuation flow
refactor: extract resume reload helper
test: cover saved resume reload state
```

Commit notes should explain:
- what changed
- why it changed
- what verification passed

### 10. Push and Update PR
Push the branch:

```bash
git push -u origin HEAD
```

If a PR is needed, include:
- summary
- test plan
- manual test notes
- screenshots or video for visible UI changes when useful
- known limitations
- linked issue if relevant

### 11. Monitor CI and Deployment
After pushing:
- check CI status
- inspect failed logs if checks fail
- fix failures in follow-up commits
- re-push and re-check
- monitor deployment if the project auto-deploys

Do not stop at push if verification still depends on CI or deployment status.

## Final Report Template
When reporting completion, include:
- exact bug or feature description
- files changed
- implementation summary
- tests run and results
- lint, typecheck, and build results
- manual test results
- review findings and fixes
- commit, push, and PR status
- remaining caveats or blockers

## Common Pitfalls
- coding before defining success criteria
- skipping the failing test for a bug
- validating only the happy path
- hiding unrelated existing failures
- committing unrelated files
- pushing without checking CI
- confusing localhost verification with production verification
- skipping browser console checks for UI work
- over-refactoring beyond scope

## Verification Checklist
- [ ] request understood
- [ ] branch and working tree checked
- [ ] success criteria defined before coding
- [ ] task plan created for non-trivial work
- [ ] failing test written, or exception explained
- [ ] minimal implementation completed
- [ ] targeted tests passed
- [ ] broader validation passed or unrelated failures documented
- [ ] lint, typecheck, and build passed or unrelated failures documented
- [ ] manual test completed for UI/app flows or blocker documented
- [ ] browser console checked for UI changes
- [ ] diff reviewed for scope and secrets
- [ ] intended files committed
- [ ] branch pushed and PR updated if needed
- [ ] CI and deployment checked when relevant
