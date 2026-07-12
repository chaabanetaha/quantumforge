# Releasing QuantumForge

1. Update version in `pyproject.toml` and `quantumforge/__init__.py`.
2. Update `CHANGELOG.md`, `RELEASE_NOTES.md`, and `CITATION.cff`.
3. Run tests, Ruff, package build, and `twine check`.
4. Verify source and wheel in clean environments.
5. Replace placeholders such as `@OWNER` before public release.
6. Create an annotated `vX.Y.Z` tag.
7. Push the tag. The release workflow builds distributions and is prepared for PyPI Trusted Publishing.
8. Archive the release and record its DOI in citation metadata.

Publishing to PyPI requires configuring the repository as a trusted publisher in the PyPI project settings.
