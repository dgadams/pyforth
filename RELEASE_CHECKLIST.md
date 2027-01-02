# PyForth release checklist

Use this checklist for a manual release. Replace `X.Y.Z` with the release
version and `vX.Y.Z` with its tag. Run repository commands from the project
root (the directory containing `pyproject.toml` and `pyforth.py`). Keep `docs/roadmap.md` local;
refresh its next-release candidates after publishing, but do not include it in
the release unless requested.

## 1. Prepare the release contents

- [ ] Review the planned changes and compatibility impact. Check the current
  release requirements in `AGENTS.md` and `docs/roadmap.md`.
- [ ] Update `VERSION`, `pyproject.toml`, and `modular/forth/terminal.py` to
  `X.Y.Z`.
- [ ] Update the first line of `README.md` to `# PyForth X.Y.Z` and review any
  version-specific install, example, and reference links.
- [ ] Add a `## X.Y.Z` section at the top of `CHANGELOG.md`. Write the release
  notes there: the release workflow copies this section into the draft.
- [ ] Make the requested code, regression, and documentation changes. Do not
  edit generated reference outputs directly.
- [ ] Edit the relevant sources under `docs/content/`, `docs/extensions.md`,
  word metadata in `modular/forth/words/core.py` or `modular/shell/words.py`,
  and/or `LICENSE` as needed.
- [ ] If source changes require it, update `README.md`, `docs/README.md`,
  examples, or release workflow files in the same release preparation.

## 2. Rebuild and review both references

From the repository root, run:

```sh
./docs/build-reference.sh
```

This refreshes generated indexes, vocabulary material, source listings, README
page links, and both reference editions. If the script needs ReportLab, it
creates `.venv-docs` and installs the dependency; that first install needs
internet access.

- [ ] Review `docs/pyforth-reference.md`, including tables, examples, anchors,
  and links.
- [ ] Open `docs/pyforth-reference.pdf` and review its contents, page numbers,
  section links, word links, tables, examples, and changed page breaks.
- [ ] Confirm README links to the PDF point to the correct pages after any
  reordering.
- [ ] Confirm generated changes are expected with `git status` and
  `git diff --stat`.

See [docs/README.md](docs/README.md) for detailed source and manual editing
instructions, including Windows commands.

## 3. Verify the checkout and portable package

Run the release checks locally before committing:

```sh
python3 -m unittest discover -s regression -v
python3 tools/make_portable.py --output dist
```

This updates the local `dist/pyforth-X.Y.Z/` folder and ZIP. The release
workflow separately builds and uploads its ZIP on GitHub; it does not update
the local `dist/` directory. Keep `dist/` ignored and don't commit those local
builds.

On Windows, use `py` in place of `python3` where appropriate. Check both
launchers and the portable archive:

```sh
python3 pyforth.py --version
python3 pfsh.py --version
```

- [ ] Both commands report version `X.Y.Z`.
- [ ] The complete regression suite passes.
- [ ] `dist/pyforth-X.Y.Z/` and `dist/pyforth-X.Y.Z.zip` contain the intended
  files, including both reference formats.
- [ ] Inspect the final diff. Confirm there are no temporary files, personal
  libraries, or unrelated changes staged for the release.

The tag-triggered workflow repeats the test matrix, rebuilds and checks both
references, rebuilds the portable ZIP, checks its contents and versions,
computes a SHA-256 checksum, and creates a draft release.

## 4. Commit and push with GitHub Desktop

- [ ] In GitHub Desktop, select the PyForth repository and the intended branch
  (normally `main`). Review the changed files and diff.
- [ ] Commit the release preparation. Use a clear message such as
  `Prepare PyForth X.Y.Z release`.
- [ ] If documentation was edited in a separate commit, commit it too. Make
  sure both commits are on the branch before tagging.
- [ ] Push the branch to origin and wait for GitHub Desktop to report that the
  push completed. Check that the GitHub repository shows the expected latest
  commit.
- [ ] In History, select the final release commit and choose **Create Tag…**.
  Name the tag exactly `vX.Y.Z`.
- [ ] Push origin again so the tag is sent to GitHub. Wait for **push complete**.
- [ ] Open the repository's **Tags** page and confirm `vX.Y.Z` points to the
  final release commit. Do not move or replace a tag after publishing.

## 5. Watch the tag workflow

- [ ] Open the repository's **Actions** page and open the run for tag `vX.Y.Z`.
- [ ] Wait for all test matrix jobs to finish. GitHub-hosted macOS jobs can
  remain queued when runner capacity is limited.
- [ ] Confirm the release workflow finishes successfully. If a job fails,
  inspect its log, fix the source, rebuild and verify, then make a new commit
  and use a new release version/tag as appropriate. Never move an existing
  release tag to a different commit.

The workflow creates or refreshes a **draft**. It does not publish the release
automatically and refuses to replace a release that is already published.

## 6. Review and publish the draft

- [ ] Open **Releases** and select the `vX.Y.Z` draft.
- [ ] Confirm the title is `PyForth X.Y.Z` and the notes match the `X.Y.Z`
  section in `CHANGELOG.md`.
- [ ] Confirm the assets include `pyforth-X.Y.Z.zip`, its `.sha256` checksum,
  `pyforth-reference.pdf`, and `pyforth-reference.md`.
- [ ] Download or inspect the assets. Check the portable ZIP opens and contains
  both references; confirm the checksum file names the matching ZIP.
- [ ] Review the tag and commit shown on the draft. Confirm they are the
  intended release commit.
- [ ] When the notes and assets are ready, click **Publish release** in GitHub.
- [ ] Reopen **Releases** and confirm `PyForth X.Y.Z` is published and marked
  Latest. GitHub creates the source ZIP and tar.gz from the tag; do not upload
  duplicate source archives.

## 7. After publishing

- [ ] Confirm the published release page and downloads are accessible.
- [ ] Refresh the local `docs/roadmap.md` candidates for the next release, but
  keep that planning file untracked or local unless the user asks to publish
  it.
- [ ] Start the next release from the published version and its changelog.

## Workflow reference

- `.github/workflows/tests.yml` runs the regression suite on supported Python
  versions and operating systems. `workflow_call` lets the release workflow
  reuse the same matrix.
- `.github/workflows/release.yml` runs for tags matching `v*.*.*`, validates
  the tag against `VERSION`, the README, and changelog, builds and checks
  both reference files and the portable package, then creates or refreshes a
  GitHub draft release.
- [Documentation editing and build guide](docs/README.md)
