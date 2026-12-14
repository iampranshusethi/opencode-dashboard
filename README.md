# My OpenCode '26 dashboard

Live status of my OpenCode '26 pull requests: bot check, points pending, points awarded, plus a list of drafted work.

- **Page:** https://iampranshusethi.github.io/opencode-dashboard/
- **Updates:** every 15 minutes via GitHub Actions (`.github/workflows/update.yml`). Use *Actions → Update dashboard → Run workflow* for an instant refresh.
- **Data:** PRs are read from GitHub with the workflow's read-only token. `drafts.json` lists work not yet opened as a PR.
