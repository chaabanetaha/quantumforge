# Public repository publishing checklist

- [ ] Create the GitHub repository.
- [ ] Replace `@OWNER` in `.github/CODEOWNERS` with the real GitHub username or team.
- [ ] Set the default branch to `main`.
- [ ] Enable branch protection and require CI checks.
- [ ] Enable private vulnerability reporting.
- [ ] Configure the `pypi` GitHub environment.
- [ ] Register the GitHub workflow as a PyPI trusted publisher.
- [ ] Confirm the `quantumforge-laptop` PyPI project name is available or owned.
- [ ] Create a Zenodo/GitHub integration and reserve a DOI.
- [ ] Add the final repository and DOI URLs to `CITATION.cff` and `pyproject.toml`.
- [ ] Add an independent scientific reviewer to `MAINTAINERS.md`.
- [ ] Review third-party licenses before bundling any data or executable.
