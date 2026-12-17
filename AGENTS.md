# Repository rules

Work only in this repository unless explicitly authorized. Use task branches and PRs; do not alter the Bible app or Bible-RAG. Never commit generated archives or credentials. Keep HANDOVER.md updated with decisions, tests, blockers and exact next steps, especially before context exhaustion. Preserve upstream text and source references; never silently infer a disputed verse mapping. Do not publish or overwrite an immutable version unless all release gates pass. New editions need explicit license/source review and integrity checks.

## Pull requests and CI

- Open every PR as a draft: `gh pr create --draft`. CI skips draft PRs and branch pushes; it runs on `main`, on ready PRs and on manual dispatch.
- Before every push, run the CI steps locally (at least `python -m unittest discover -s tests -v`, plus the build/validation scripts of `.github/workflows/ci.yml` that your change touches). Do not push a commit whose tests fail; a failing CI run emails the owner.
- Need CI or its artifacts while the PR is a draft? Run it once, on purpose: `gh workflow run ci.yml --ref <branch>`, then `gh run watch`.
- Mark the PR ready (`gh pr ready`) only when the local checks pass and the work is done; that runs CI once. Merge only on a green run of the current head.
