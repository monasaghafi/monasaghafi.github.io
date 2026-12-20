# Updating project files automatically

When a project is finished, its screenshots, poster or PDF on the portfolio
update by themselves. The flow:

1. In the project's repository, put the final files in a `portfolio/` folder
   (for example `portfolio/home.png`, `portfolio/poster.pdf`).
2. Publish a **Release** for the project on GitHub (Releases → Draft a new
   release). The release is what marks the project as finished; ordinary
   pushes don't change the portfolio.
3. Every day at 08:00 (Tehran time) the *Sync project files* action in this
   repository reads the latest release of each project, copies the files,
   rebuilds the WebP images and the English page, and opens a pull request.
   Merge it and the site updates. Nothing changes without that review.

To run it right away: Actions → *Sync project files* → *Run workflow*
(optionally with one repository and tag).

## Which files go where

`tools/projects.json` lists the projects. Each file has:

- `from`: a path in the project's repository at the release tag, or
  `asset:NAME` for a file attached to the release itself;
- `to`: the file in this repository that the page uses. Pictures are
  converted to its format, so a PNG screenshot can replace a `.jpg`.

A file missing from a release is skipped with a warning, and the old one
stays. A new picture needs a line in `SOURCES` in `tools/optimize_images.py`
and an `<img>` in `index.html`; this sync only replaces existing files.

## One-time settings

- Settings → Actions → General → Workflow permissions: tick **Allow GitHub
  Actions to create and approve pull requests**.
- Private project repositories: create a fine-grained token with *Contents:
  read* on those repositories and save it here as the secret
  `PORTFOLIO_SYNC_TOKEN`. Public repositories need nothing.

## Optional: update right when a release is published

Instead of waiting for the daily run, a project can call this repository as
soon as it is released. It needs a token with *Contents: read and write* on
`monasaghafi.github.io`, saved in the project as the secret `PORTFOLIO_TOKEN`.
Then add `.github/workflows/portfolio.yml` to the project:

```yaml
name: Update portfolio
on:
  release:
    types: [published]
jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - run: >
          curl -sf -X POST
          -H "Authorization: Bearer ${{ secrets.PORTFOLIO_TOKEN }}"
          -H "Accept: application/vnd.github+json"
          https://api.github.com/repos/monasaghafi/monasaghafi.github.io/dispatches
          -d '{"event_type":"project-released","client_payload":{"repo":"${{ github.repository }}","tag":"${{ github.event.release.tag_name }}"}}'
```
