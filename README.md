<h1><img src="./docs/ko-pulse.svg" width="100%" alt="KO Pulse — GitHub profile automation" /></h1>

KO Pulse updates [Kamil’s GitHub profile](https://github.com/kamilolczykcom) on a daily schedule at **00:00 Europe/Warsaw**. The public profile receives aggregate numbers and site status, not the list of private repositories or their commit messages.

| Panel | What it publishes |
| --- | --- |
| Commit counter | Distinct commits by the selected author on selected default branches. Time windows use the committer date: total, last 365 days, last 30 days and last 24 hours. |
| Daily site check | The latest HTTPS result for `kamilolczyk.com`, then `loomsix.com`, with the observation time in UTC. This is a daily snapshot, not continuous uptime monitoring. |

## Setup

1. Push this project, including `.github/workflows/count.yml`, to the default branch of the `profilecounter` repository. Enable GitHub Actions here; the profile repository does not need a workflow.
2. Prepare the public profile with its `assets/commit-count.svg` and matching image tag in the root README. The clean-start public profile already contains these.
3. Under **Settings → Secrets and variables → Actions**, add repository secrets:
   - `COUNT_REPOS`: space-separated `owner/repo` names, or `*` for owned repositories visible to the count token.
   - `COUNT_TOKEN`: a fine-grained token limited to the repositories to count, with Contents read access.
   - `PROFILE_PUSH_TOKEN`: a separate fine-grained token for the public profile repository only, with Contents read and write access. The target branch must allow the token owner to push.
4. Select **Actions → KO Pulse → Run workflow**. Check the run result and the public profile. Tokens and repository selections belong in Actions secrets, not in Git.

The workflow already sets `COUNT_AUTHOR` to `kamilolczykcom`. If commit retrieval fails, it keeps the previous public count and still attempts to publish the site check.

## Test locally

```sh
python3 -m unittest discover -s tests
```

Tests run offline using only the Python standard library.
