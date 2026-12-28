# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.2] - 2026-12-28

### Changed

- Acceptance tests and docs now target Gravitee AM 4.14.8. The acceptance images move from 4.14.7 (#82, #83) to 4.14.8.
- Refresh the bundled OpenAPI reference to 4.14.8. The snapshot still has 213 paths and 276 schemas. No paths or schemas were added or removed. Compared with 4.14.7, only `info.version` changed. Compared with 4.14.3, `ClientRegistrationSettings` and `PatchClientRegistrationSettings` gain `restrictEphemeralPortsToIpLiterals` (boolean; schema default false). A loopback redirect URI accepts any port only for loopback IP literals (`127.0.0.1`, `[::1]`); `localhost` then requires the registered port. The domain resource does not model the field. A domain update copies the current `clientRegistrationSettings` object and only overwrites the modeled flags, so the field is kept. Set it through `settings_json`. A create omits it, so a new domain keeps the server default. The get-alert-notifier description now requires `DOMAIN_ALERT_NOTIFIER[READ]` instead of `[LIST]`. Compared with 4.14.6, the only further change is the `OIDCSettings.allowAllToolScopes` description: when the value is not set (domains created before the setting existed), the gateway treats it as true. New domains still default to false. A domain update copies the current `oidc` object and does not write this field, so an absent value stays absent. Provider resources are unchanged.
- Update the local installation version and usage example to 0.3.2

### Fixed

- `scripts/openapi/extract_image.py` follows Docker Hub blob redirects without forwarding the registry bearer token. Docker Hub returns a pre-signed S3 URL, and sending `Authorization` with that URL makes the download fail, so the Linux fallback in `scripts/update-openapi.sh` could not refresh the snapshot.

## [0.3.1] - 2026-12-15

### Changed

- Acceptance tests and docs now target Gravitee AM 4.14.3 (#74, #73).
- Refresh the bundled OpenAPI reference to 4.14.3. The snapshot still has 213 paths and 276 schemas. `OIDCSettings` and `PatchOIDCSettings` gain `allowAllToolScopes` (boolean; new domains default to false). Domain updates copy the current `oidc` object, so the field is kept. Set it through `settings_json`. Provider resources are unchanged.
- Update the local installation version and usage example to 0.3.1

### Security

- Upgrade `golang.org/x/net` from v0.62.0 to v0.64.0 and Go from 1.27.4 to 1.27.5 so `govulncheck ./...` is clean (GO-2026-7052 / CVE-2026-97047)

## [0.3.0] - 2026-12-08

### Added

- `graviteeam_application` accepts Gravitee AM 4.14 Lightweight JWT settings on `oauth_settings.lightweight_jwt_settings` (`enabled`, `allowed_access_token_claims`, `allowed_id_token_claims`). Typed fields override the same keys in `settings_json`. Omitting the attribute leaves the server default out of state.

### Changed

- Acceptance stack and documented target bumped to Gravitee AM 4.14.0 (#68, #67).
- Refresh the bundled OpenAPI reference to 4.14.0. The snapshot still has 213 paths and grows from 275 schemas to 276. `ApplicationLightweightJwtSettings` is new. `Application` and `ClientSecret` gain read-only `key` and `managedBy`. `CertificateEntity` and `FilteredIdentityProviderInfo` gain `configurationReadable`. Lightweight JWT is modeled on `graviteeam_application` (see Added).
- Domain updates keep unmanaged `tokenExchangeSettings`, including `allowRefreshTokensFromOtherClients` (AM 4.13.8, schema default true). Set token exchange settings through `settings_json`.
- Acceptance stack and documented target bumped to Gravitee AM 4.13.8.
- Refresh the bundled OpenAPI reference to 4.13.8. The snapshot still has 213 paths and 275 schemas. `TokenExchangeSettings` gains `allowRefreshTokensFromOtherClients`; provider resources are unchanged.
- Acceptance stack and documented target bumped to Gravitee AM 4.13.6.
- Upgrade the test-only dependency `github.com/stretchr/testify` from v1.11.1 to v1.12.1
- Update the local installation version and usage example to 0.3.0

### Fixed

- `scripts/update-openapi.sh` builds `docs/openapi.yaml` from the `graviteeio/am-management-api:<version>` image. The manifest digest is verified, `make check-openapi-generator` checks the committed generator jar, and the no-Docker fallback runs only on Linux. Raw files on `gravitee-io/gravitee-access-management` return 404.

## [0.2.1] - 2026-11-12

### Changed

- Move the acceptance-test MongoDB image from 6.0 to `mongo:8.2` and ignore Dependabot updates to `mongo` versions >= 8.3. Gravitee AM 4.13 supports MongoDB 4.4–8.2, so 8.2 is the top of that range and going beyond it is a manual decision. Set `GLIBC_TUNABLES=glibc.pthread.rseq=1` on the MongoDB container so 8.2 starts on GitHub-hosted runners: they report kernel `7.0.0`, which trips the rseq startup check (SERVER-121912), and Ubuntu's fix level is not visible in `uname -r` (SERVER-136848). glibc then owns rseq and TCMalloc leaves its per-CPU cache off
- Target Gravitee AM 4.13.3 for Management API and Gateway (#37, #38)
- Refresh the bundled OpenAPI reference to 4.13.3. The snapshot still has 213 paths and 275 schemas; only the document version changed from 4.13.2, so provider resources are unchanged
- Upgrade the Go toolchain from 1.26.10 to 1.27.3, including the `crypto/x509` CA trust mitigation (CVE-2026-111943)
- Upgrade `golangci-lint` from v2.11.4 to v2.15.0 so lint can typecheck Go 1.27
- Update the local installation version and usage example to 0.2.1

### Fixed

- Upgrade Go from 1.27.3 to 1.27.4 so `govulncheck ./...` is clean (GO-2026-6859 / CVE-2026-97054)

## [0.2.0] - 2026-11-07

### Changed

- Update the Gravitee AM compatibility target, local acceptance stack, and OpenAPI refresh default to 4.13.2. The Management API and Gateway images move together; the Gateway pin landed ahead of this change in #34
- Refresh the upstream 4.13.2 API reference (213 paths and 275 schemas, up from 205 paths and 249 schemas in 4.12.7)
- Point `graviteeam_trust_domain` at `/trusted-domains`. The resource name is the trusted-domain label and the SPIFFE trust domain, and the JWKS URL is sent as `keyMaterial`
- Keep domain `keyRetrievalSettings` when a domain is updated, and record that `data_plane_id` cannot change after creation on AM 4.13
- Keep reporter `attributeMappings` and `attributeMappingEventTypes` on update so an AM 4.13 reporter change does not clear mappings the provider does not manage yet
- Document the AM 4.13 gaps that stay unmanaged: deprecated `/trust-domains`, protected-resource flows, current-user preferences, and the new read-only license, installation, cursor, and Cross App Access catalogs
- Upgrade `golang.org/x/oauth2` from 0.36.0 to 0.37.0 (#26)
- Update the local installation version and usage example to 0.2.0

### Fixed

- Upgrade Go to 1.26.10 and `golang.org/x/net` to v0.62.0 so `govulncheck ./...` is clean (GO-2026-6809, GO-2026-6617, GO-2026-6613, GO-2026-6612, GO-2026-6611, GO-2026-6610, GO-2026-6608, GO-2026-6607, GO-2026-6605, GO-2026-6603, GO-2026-6866, GO-2026-6860)
- Send the trust-domain acceptance domain's JWKS policy through `keyRetrievalSettings`, which is where AM 4.13 enforces HTTP and private-address checks

## [0.1.1] - 2026-10-01

### Changed

- Update the Gravitee AM compatibility target, local acceptance stack, and OpenAPI refresh default to 4.12.7
- Refresh the upstream 4.12.7 API reference; all 205 paths and 249 schemas remain unchanged from 4.12.6
- Update the local installation version and usage example to 0.1.1

### Fixed

- Upgrade `google.golang.org/grpc` to 1.83.2 to remediate reachable vulnerabilities GO-2026-6443 and GO-2026-6348
- Make trust-domain acceptance tests independent of external DNS and Google availability by serving a public test JWKS in the local Compose stack

## [0.1.0] - 2026-09-13

### Added

- Align README/CONTRIBUTING with the current Go 1.26.8 toolchain requirement and full resource inventory
- Upgrade Go to 1.26.8 to remediate reachable standard-library vulnerabilities GO-2026-6218, GO-2026-6090, GO-2026-5972, and GO-2026-5026
- Add `group_mapper` support to `graviteeam_identity_provider`
- Add an OpenAPI coverage audit script and document the current resource/data source gaps
- Add `graviteeam_org_group` for organization-level group management
- Add `graviteeam_domain_flow` for domain-level authentication flow management
- Add `graviteeam_org_reporter` for organization-level reporter management
- Add `graviteeam_org_form` for organization-level form templates
- Add `graviteeam_org_entrypoint` for organization-level entrypoint management
- Add `graviteeam_org_user` for organization-level user management with a sensitive initial password
- Add `graviteeam_org_group_members` for organization-level group membership management
- Add `graviteeam_org_member` for organization-level membership role assignments
- Add `graviteeam_domain_member` for domain membership role assignments
- Add `graviteeam_application_member` for application membership role assignments
- Add `graviteeam_protected_resource_member` for protected resource membership role assignments
- Add `graviteeam_application_secret` for application client secret lifecycle management
- Add `graviteeam_protected_resource_secret` for protected resource client secret lifecycle management
- Add `graviteeam_identity_provider_password_policy` for identity provider password policy assignments
- Add `graviteeam_domain_certificate_settings` for domain fallback certificate settings
- Add `graviteeam_generated_certificate` for generated system certificate lifecycle management
- Add `graviteeam_alert_trigger` for domain alert trigger configuration
- Add `graviteeam_org_user_token` for organization user account token lifecycle management
- Add `graviteeam_user_certificate_credential` for domain user certificate credential lifecycle management
- Add `graviteeam_authorization_engine` for domain authorization engine plugin management
- Add user runtime collection data sources for consents, credentials, devices, factors, and identities
- Add `graviteeam_plugins` for platform plugin catalogs, plugin details, and plugin schemas
- Add platform and environment metadata data sources
- Add `graviteeam_domain_metadata` for active password policy and certificate public key metadata
- Add `graviteeam_permissions_metadata` for environment, domain, application, and protected resource member permission metadata
- Add `graviteeam_admin_metadata` for organization audits, organization environments, domain HRID lookup, and user audits
- Add `graviteeam_application_metadata` for application analytics and UMA resources
- Add `graviteeam_self_metadata` for authenticated user profile and notifications
- Add `graviteeam_trust_domain` for workload identity trust domains backed by a JWKS URL
- Add `graviteeam_applications` for page and cursor application search
- Add `graviteeam_form_preview` and `graviteeam_password_policy_evaluation` read-like POST data sources
- Add policy plugin documentation support to `graviteeam_plugins`
- Add `metadata_json` support to `graviteeam_application`
- Add `settings_json` support to `graviteeam_domain` for advanced domain patch settings

- Provider configuration with OAuth2 authentication (`api_url`, `client_id`, `client_secret`, `organization_id`, `environment_id`)
- 53 resources:
  - `graviteeam_domain` — Security domain (equivalent Keycloak Realm)
  - `graviteeam_domain_certificate_settings` — Domain fallback certificate settings
  - `graviteeam_generated_certificate` — Generated system certificate
  - `graviteeam_domain_flow` — Domain authentication flow list
  - `graviteeam_domain_member` — Domain membership role assignment
  - `graviteeam_application` — OAuth2/OIDC application with IdP rules, MFA, OAuth settings
  - `graviteeam_application_email` — Application email templates and overrides
  - `graviteeam_application_flow` — Application-specific flows
  - `graviteeam_application_form` — Application-specific forms
  - `graviteeam_application_member` — Application membership role assignment
  - `graviteeam_application_secret` — Application client secret
  - `graviteeam_identity_provider` — Identity provider (inline, JDBC, HTTP, OAuth2) with mappers and role mapping
  - `graviteeam_identity_provider_password_policy` — Identity provider password policy assignment
  - `graviteeam_factor` — MFA factor (TOTP, EMAIL, SMS)
  - `graviteeam_user` — Domain user with pre-registration support
  - `graviteeam_user_certificate_credential` — Domain user certificate credential
  - `graviteeam_password_policy` — Password complexity rules
  - `graviteeam_protected_resource` — Protected MCP server resource with generated OAuth credentials
  - `graviteeam_protected_resource_member` — Protected resource membership role assignment
  - `graviteeam_protected_resource_secret` — Protected resource client secret
  - `graviteeam_scope` — OAuth2 scope
  - `graviteeam_role` — Domain-level role with OAuth scopes
  - `graviteeam_group` — User group with roles and members
  - `graviteeam_group_members` — Group membership management
  - `graviteeam_group_roles` — Group role assignments
  - `graviteeam_theme` — UI branding (colors, CSS, logo)
  - `graviteeam_trust_domain` — Workload identity trust domain backed by a JWKS URL
  - `graviteeam_form` — Custom page template (LOGIN, REGISTRATION, etc.)
  - `graviteeam_email_template` — Custom email template
  - `graviteeam_extension_grant` — Custom grant type (JWT Bearer)
  - `graviteeam_certificate` — Certificate for JWT signing (PKCS12)
  - `graviteeam_reporter` — Audit reporter plugin
  - `graviteeam_service_resource` — Shared resource plugin (SMTP, etc.)
  - `graviteeam_bot_detection` — Bot detection plugin
  - `graviteeam_device_identifier` — Device fingerprinting plugin
  - `graviteeam_auth_device_notifier` — CIBA auth device notifier
  - `graviteeam_i18n_dictionary` — Internationalization dictionary
  - `graviteeam_org_entrypoint` — Organization-level entrypoint
  - `graviteeam_org_form` — Organization-level form template
  - `graviteeam_org_group` — Organization-level group
  - `graviteeam_org_group_members` — Organization-level group membership management
  - `graviteeam_org_identity_provider` — Organization-level identity provider
  - `graviteeam_org_member` — Organization-level membership role assignment
  - `graviteeam_org_reporter` — Organization-level reporter
  - `graviteeam_org_role` — Organization-level role
  - `graviteeam_org_settings` — Organization settings singleton
  - `graviteeam_org_tag` — Organization tag
  - `graviteeam_org_user` — Organization-level user
  - `graviteeam_org_user_token` — Organization user account token
  - `graviteeam_alert_notifier` — Alert webhook notifier
  - `graviteeam_alert_trigger` — Domain alert trigger configuration
  - `graviteeam_user_role` — User role assignments
- 20 data sources:
  - `graviteeam_applications` — Search applications with page or cursor pagination
  - `graviteeam_analytics` — Read analytics data
  - `graviteeam_audits` — Read audit logs
  - `graviteeam_entrypoints` — Read domain entrypoints
  - `graviteeam_flows` — Read domain flows
  - `graviteeam_form_preview` — Render a domain form or email template preview
  - `graviteeam_password_policy_evaluation` — Evaluate a password against a domain password policy
- Import support for all resources (`terraform import`)

### Fixed

- Return Terraform diagnostics instead of panicking when creation responses contain missing or malformed resource IDs
- Report malformed organization-role permission entries without crashing the provider
- Reject import IDs with empty or whitespace-only components before writing Terraform state
- Validate provider URLs and nonblank configuration values, and reject unresolved configuration before constructing the API client
- Preserve Terraform state when an API error body mentions `404` or `not found` without an actual HTTP 404 or confirmed missing object
- Read every page of domain and organization group members, including groups with more than 100 members
- Bound OAuth token requests to 30 seconds so an unavailable token endpoint cannot block indefinitely
- Detect installed documentation tools correctly instead of reinstalling them unnecessarily

### Changed

- Centralize data-source JSON result formatting and make local Go tooling resolve the configured toolchain consistently

- Update `google.golang.org/grpc` to 1.82.1 to remediate GO-2026-6061
- Pin GoReleaser and validate complete unsigned release snapshots in CI
- Reject release archives missing checksum entries and regression-test missing or corrupt checksums
- Updated the local test stack and compatibility target from Gravitee AM 4.6.x to 4.12.6
- Refreshed the bundled Gravitee AM Management API reference from the 4.12.6 upstream tag; its 205 paths and 249 schemas are unchanged from 4.12.1
- Updated Go module dependencies to their latest compatible versions
- Fixed provider updates for resources that now require plugin `type` or `dataPlaneId` fields with newer Gravitee AM Management API versions
- Use the dedicated i18n dictionary entries endpoint when managing dictionary entries
- Use the dedicated password policy default endpoint when setting a domain default policy
- Add `enabled` management to `graviteeam_user` through the dedicated user status endpoint
- Use the dedicated organization user status endpoint when managing `graviteeam_org_user.enabled`
- Use dedicated username endpoints when updating `graviteeam_user.username` and `graviteeam_org_user.username`
- Add explicit reset password triggers to `graviteeam_user` and `graviteeam_org_user`, and a registration confirmation trigger to `graviteeam_user`
- Use the dedicated application type endpoint when updating `graviteeam_application.type`
- Manage `graviteeam_user.locked` with the dedicated user lock and unlock endpoints
- Add application `kind` support and avoid re-sending incompatible API default settings after application creation
- Preserve server-derived user display names after creation and hydrate typed application settings during import
- Harden CI and release engineering with current pinned actions, full-history secret scanning, Terraform 1.15.8 acceptance tests, and the Registry platform artifact matrix
- Update indirect Go dependencies
