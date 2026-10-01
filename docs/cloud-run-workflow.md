# Cloud Run release workflow

Pushes to **main** that change application code run **Deploy to Cloud Run**
automatically: stage a zero-traffic revision, re-check it, then promote it if
those checks pass. Docs-only commits (`docs/**` or root `*.md`) are ignored so
a README or runbook edit does not rebuild production. Blog posts under
`procurement_core/` still deploy.

`workflow_dispatch` is unchanged. Use **Actions → Deploy to Cloud Run → Run
workflow** on branch **main** to stage without promoting, promote a named
revision, or recover after a failed automatic run.

## Automatic release on main

1. **Stage.** The workflow runs the local test suites, builds only the tracked
   application files, pushes the image to Artifact Registry, and deploys its
   immutable digest at zero production traffic. It checks OAuth discovery, all
   26 tool titles, authentication challenges, Google sign-in rendering, exact
   image hashes, search, details and matching. For revisions containing the
   blog, it also verifies the index, each published post, RSS publication
   status and the exact CSS hash from the reviewed commit.
2. **Promote.** If staging succeeded, the promote job reads `revision` and
   `previous_revision` from that stage report. `previous_revision` is the
   live production revision the helper discovered while staging; it becomes
   `expected_current`. The job verifies the candidate again, moves 100% of
   traffic to that exact revision, then repeats the checks on the public
   domain.

Both jobs share a concurrency lock (`workspacealberta-cloud-run-production`)
and never cancel an active release. A second push waits; it does not interrupt
a promote mid-flight.

Promotion refuses split traffic, a stale previous revision, a revision from
another service, an image outside our registry, a source commit outside main's
history, or changed runtime credentials/configuration. If a public-endpoint
check fails after promotion, the helper restores the previous revision while
the failed candidate is still serving. The promote job then fails. A rollback
failure still fails the run; inspect Cloud Run traffic before retrying. Keep
external manual deployments separate from an active workflow run.

The helper and tests are `scripts/cloud_run_release.py` and
`tests/test_cloud_run_release.py`. Successful reports are attached to the run for
30 days; they contain public procurement evidence, not customer credentials.
The checks do not complete a customer's Google login or test token exchange.
Changes to authentication logic still need a real sign-in test before the
commit lands on main; automatic promotion will ship a merge that passes the
scripted gates.

## Manual stage or promote

Manual runs keep the original two-step contract:

1. Select **stage**. Leave the revision inputs blank. This is the same stage
   job as a push, without the follow-on promote.
2. Open the successful run's summary. Copy **revision** and **previous_revision**.
3. Run the same workflow on **main** with **promote**. Enter those values as
   **revision** and **expected_current**, respectively.

Use this when you need a tagged revision to inspect, when retrying a promote
after a rolled-back automatic run, or when recovering without rebuilding.

## Google access already configured

| Setting | Value |
| --- | --- |
| Project / region | `workspacealberta-prod` / `northamerica-northeast1` |
| Service | `workspacealberta` |
| Deployment service account | `github-cloud-run@workspacealberta-prod.iam.gserviceaccount.com` |
| Workload Identity provider | `projects/983058968342/locations/global/workloadIdentityPools/github-releases/providers/workspacealberta` |
| Repository variables | `GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_DEPLOY_SERVICE_ACCOUNT` |

GitHub uses short-lived OIDC credentials through Workload Identity Federation.
There is no downloaded service-account key or GCP credential stored in GitHub
Secrets. The provider accepts only repository ID `1112614818`, owner ID
`76745467`, branch `refs/heads/main`, this workflow file
(`HarleyCoops/WorkspaceAlberta/.github/workflows/deploy-cloud-run.yml@refs/heads/main`),
and the `workflow_dispatch` **or** `push` event.

The original trust allowed `workflow_dispatch` only. Automatic deploys need
the Workload Identity Federation attribute condition to allow `push` as well,
for example:

```
assertion.event_name == "workflow_dispatch" || assertion.event_name == "push"
```

No new GitHub secret or environment is required. Renaming the workflow or
changing the release branch still requires updating that trust.

The deployment account has:

- `roles/run.developer` on the existing `workspacealberta` service.
- `roles/artifactregistry.writer` on the Montréal `cloud-run-source-deploy` repository.
- `roles/iam.serviceAccountUser` on the existing Cloud Run runtime identity,
  `983058968342-compute@developer.gserviceaccount.com`.

The repository's federated principal has `roles/iam.workloadIdentityUser` on
the deployment account. It has no project-wide owner/editor grant or direct
Secret Manager access. The runtime keeps its existing environment and secret
bindings; the workflow does not replace them or change Google callback URLs,
SMTP, ingress, public access, billing, or database schema.

This setup follows Google's [GitHub authentication action](https://github.com/google-github-actions/auth),
[deployment pipeline federation guidance](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines),
and [Cloud Run deployment permissions](https://cloud.google.com/run/docs/deploying).

## Emergency rollback

The last successful release summary records `previous_revision`. After a failed
automatic promote the helper already tries to restore that revision. If
production is still on the bad revision, move traffic back without rebuilding
or editing credentials:

```bash
gcloud run services update-traffic workspacealberta \
  --project workspacealberta-prod --region northamerica-northeast1 \
  --to-revisions=PREVIOUS_REVISION=100
```

Replace `PREVIOUS_REVISION` with the exact name from the failed run (or from
`gcloud run services describe workspacealberta --project workspacealberta-prod --region northamerica-northeast1`).
Never substitute `LATEST`.

A known archival-page rollback target is
`workspacealberta-google-live-faca0c611e08`:

```bash
gcloud run services update-traffic workspacealberta \
  --project workspacealberta-prod --region northamerica-northeast1 \
  --to-revisions=workspacealberta-google-live-faca0c611e08=100
```

Re-run the OAuth and procurement verification scripts against the public
endpoint after a manual rollback. To retry a good staged revision after
rollback, use **workflow_dispatch** **promote** with that `revision` and the
revision that is serving now as `expected_current`.

## Initial verification

The stage and promote helper was exercised from the authenticated deployment
machine for the archival-page release. Unit tests cover stale traffic, changed
runtime identity, failed candidate checks, concurrent promotions, successful
promotion, and rollback after a failed production check. Actionlint validates
the workflow. The GitHub-hosted OIDC run can be exercised after this workflow
is merged to main; the trust deliberately rejects feature branches.
