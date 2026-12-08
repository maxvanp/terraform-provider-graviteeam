# v0.3.0 release preparation

Prepared on 2026-12-08. This note follows the v0.2.1 release record and
describes the changes that will ship as v0.3.0. It is not a publication
record. This change does not create a `v0.3.0` tag, a GitHub Release, or a
Terraform Registry version.

Publishing is a later push of tag `v0.3.0` on main. That push runs
[`.github/workflows/release.yml`](../.github/workflows/release.yml). The
workflow publishes a GitHub Release with GoReleaser. Previous provider
releases were published by `github-actions[bot]`. The latest published
release remains
[v0.2.1](https://github.com/maxvanp/terraform-provider-graviteeam/releases/tag/v0.2.1).

The changes since v0.2.1 are already on main. The tip before this
preparation commit is
[`3216f3fd9c872d9be879beaf8491470ec6810f6c`](https://github.com/maxvanp/terraform-provider-graviteeam/commit/3216f3fd9c872d9be879beaf8491470ec6810f6c),
which merges pull request
[#70](https://github.com/maxvanp/terraform-provider-graviteeam/pull/70).

Version **0.3.0** is a minor bump, not 0.2.2. `graviteeam_application` gains
`oauth_settings.lightweight_jwt_settings`, and the compatibility target moves
from Gravitee AM 4.13.3 to Gravitee AM 4.14.0.

## Changes

- `graviteeam_application` accepts Gravitee AM 4.14 Lightweight JWT settings
  on `oauth_settings.lightweight_jwt_settings` (`enabled`,
  `allowed_access_token_claims`, `allowed_id_token_claims`). Typed fields
  override the same keys in `settings_json`. Omitting the attribute leaves
  the server default out of state (#70).
- The acceptance stack and documented target move to Gravitee AM 4.14.0.
  Management API and Gateway images move together, through 4.13.6 (#54, #55),
  4.13.8 (#59, #61), and 4.14.0 (#68, #67).
- The bundled OpenAPI reference is refreshed for 4.13.6 (#58), 4.13.8 (#65),
  and 4.14.0 (#69). The 4.14.0 snapshot still has 213 paths and grows from
  275 schemas to 276. `ApplicationLightweightJwtSettings` is new.
  `Application` and `ClientSecret` gain read-only `key` and `managedBy`.
  `CertificateEntity` and `FilteredIdentityProviderInfo` gain
  `configurationReadable`. The 4.13.8 snapshot adds
  `allowRefreshTokensFromOtherClients` on `TokenExchangeSettings`. Domain
  updates keep unmanaged `tokenExchangeSettings`, including that field
  (schema default true). Set token exchange settings through `settings_json`.
- `scripts/update-openapi.sh` builds `docs/openapi.yaml` from the
  `graviteeio/am-management-api:<version>` image. The manifest digest is
  verified, `make check-openapi-generator` checks the committed generator
  jar, and the no-Docker fallback runs only on Linux (#66).
- The test-only dependency `github.com/stretchr/testify` moves from v1.11.1
  to v1.12.1 (#64).
- The acceptance proxy moves from `nginx:1.31.8-alpine` to
  `nginx:1.31.9-alpine` (#56) and then `nginx:1.31.10-alpine` (#60). MongoDB
  stays `mongo:8.2`.
- `actions/setup-go` moves from 7.0.0 to 7.1.0 (#53).
- Go stays at 1.27.4. `golangci-lint` stays at v2.15.0. GoReleaser stays at
  v2.17.1, and `goreleaser/goreleaser-action` stays at v7.3.0.
- The local installation version (`make install`) and the README usage
  example are 0.3.0. `CHANGELOG.md` moves the former `[Unreleased]` entries
  into `[0.3.0] - 2026-12-08` and leaves `[Unreleased]` empty.

## Validation

Nine checks on `3216f3fd9c872d9be879beaf8491470ec6810f6c` completed
successfully:

| Check | Result |
| --- | --- |
| [Workflow Lint](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585/job/147398441175) | success |
| [Lint](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585/job/147398441192) | success |
| [Build](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585/job/147398441131) | success |
| [Unit Tests](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585/job/147398440614) | success |
| [Acceptance Tests](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585/job/147399414142) | success |
| [Secret Scan](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459669/job/147398442220) | success |
| [Vulnerability Scan](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459669/job/147398441725) | success |
| [Verify Generated Docs](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459850/job/147398441633) | success |
| [Snapshot Artifacts](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459582/job/147398440212) | success |

Workflow runs:
[Tests](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459585),
[Security](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459669),
[Documentation](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459850),
and
[Release Check](https://github.com/maxvanp/terraform-provider-graviteeam/actions/runs/48043459582).

The v0.2.1 record did not claim a post-download signature check or a
Terraform Registry install, because those checks need a published release.
The `v0.3.0` tag is not created here, so this file does not claim them
either.
