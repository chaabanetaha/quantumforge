# Publish QuantumForge 1.0 to chaabanetaha/quantumforge

The target repository is:

`https://github.com/chaabanetaha/quantumforge`

It must be empty before the first push.

## 1. Install GitHub CLI (recommended)

```powershell
winget install --id GitHub.cli
```

Close and reopen PowerShell, then authenticate:

```powershell
gh auth login
```

Choose GitHub.com, HTTPS, and browser authentication. Never paste a token into project files.

## 2. Publish the repository

From the root of this Git working tree:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\publish_to_github.ps1
```

The script pushes `main` and the `v1.0.0` tag.

## 3. Check CI

Open the Actions page and wait for the CI, documentation, and package workflows.

## 4. Create the GitHub release

Build the distributions if needed:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip build
python -m build
```

Then create the release:

```powershell
.\create_github_release.ps1
```

## 5. Recommended repository settings

- Enable Issues and Discussions.
- Protect `main` after the first successful CI run.
- Require pull requests and passing CI before merge.
- Enable Dependabot and secret scanning.
- Configure GitHub Pages from the documentation workflow when ready.
- Register the repository as a PyPI Trusted Publisher before publishing the package.
