# Public repository status

QuantumForge 1.0 is prepared as a complete local Git repository with an initial release commit and `v1.0.0` tag.

It has **not** been uploaded to GitHub, PyPI, or Zenodo from this build environment. Publishing requires the project owner's accounts and explicit repository/organization choice.

## Publish to GitHub

1. Create an empty public repository, suggested name: `quantumforge`.
2. Replace `@OWNER` in `.github/CODEOWNERS` with the real GitHub user or team.
3. In the local repository run:

```bash
git remote add origin https://github.com/YOUR_ACCOUNT/quantumforge.git
git push -u origin main
git push origin v1.0.0
```

4. Enable branch protection for `main` and require the CI, Package, and Documentation checks.
5. Follow `docs/PUBLISHING_CHECKLIST.md` before publishing distributions.

## Restore from the Git bundle

```bash
git clone QuantumForge-v1.0.0.git.bundle quantumforge
cd quantumforge
git switch main
```
