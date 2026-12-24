# homebrew-kalascan

Homebrew tap for [KalaScan](https://github.com/wahidhendrawan/KalaScan).

```bash
brew tap wahidhendrawan/kalascan
brew trust wahidhendrawan/kalascan
brew install kalascan
```

## Bumping the formula

`Formula/kalascan.rb` tracks the latest stable KalaScan release.

The [`Bump formula`](.github/workflows/bump-formula.yml) workflow runs daily and
on demand (`workflow_dispatch`). It reads the latest KalaScan release from the
GitHub API, takes the sha256 for `kalascan-universal-apple-darwin.tar.gz` from
the release's `.sha256` asset, and commits the updated `url` and `sha256` to
`main` when they change. When the formula is already current, the workflow
exits without creating a commit.

To bump manually, update `url` and `sha256` in `Formula/kalascan.rb` or run:

```bash
python3 scripts/bump-formula.py
```

The [`CI`](.github/workflows/ci.yml) workflow validates the formula on macOS
(`ruby -c`, `brew style`, `brew audit`, install and `kalascan --version` smoke
test) and checks the bump script's Python syntax for every push and pull
request.
