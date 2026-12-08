package application_test

import (
	"context"
	"fmt"
	"reflect"
	"testing"

	"github.com/hashicorp/terraform-plugin-testing/helper/resource"
	"github.com/hashicorp/terraform-plugin-testing/terraform"

	"github.com/maxvanp/terraform-provider-graviteeam/internal/acctest"
	"github.com/maxvanp/terraform-provider-graviteeam/internal/client"
)

func TestAccApplication_basic(t *testing.T) {
	resource.Test(t, resource.TestCase{
		ProtoV6ProviderFactories: acctest.TestAccProtoV6ProviderFactories,
		Steps: []resource.TestStep{
			// Create and Read
			{
				Config: acctest.ProviderConfig + `
resource "graviteeam_domain" "test" {
  name        = "test-acc-app"
  description = "Domain for application acceptance test"

  oidc {
    allow_localhost_redirect_uri   = true
    allow_http_scheme_redirect_uri = true
  }
  login_settings {}
}

resource "graviteeam_application" "test" {
  domain_id   = graviteeam_domain.test.id
  name        = "Test Application"
  type        = "WEB"
  description = "Acceptance test application"
  metadata_json = jsonencode({
    tenant = {
      id   = "tenant-a"
      name = "Tenant A"
    }
  })

  oauth_settings {
    redirect_uris  = ["http://localhost:5000/auth"]
    grant_types    = ["authorization_code", "refresh_token"]
    response_types = ["code"]
    scopes         = ["openid", "profile", "email"]
  }
}
`,
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckResourceAttrSet("graviteeam_application.test", "id"),
					resource.TestCheckResourceAttrSet("graviteeam_application.test", "domain_id"),
					resource.TestCheckResourceAttrSet("graviteeam_application.test", "client_id"),
					resource.TestCheckResourceAttrSet("graviteeam_application.test", "client_secret"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "name", "Test Application"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "type", "WEB"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "description", "Acceptance test application"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "metadata_json", `{"tenant":{"id":"tenant-a","name":"Tenant A"}}`),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.redirect_uris.#", "1"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.redirect_uris.0", "http://localhost:5000/auth"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.grant_types.#", "2"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.response_types.#", "1"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.scopes.#", "3"),
				),
			},
			// ImportState (ignore client_secret since API masks it)
			{
				ResourceName:      "graviteeam_application.test",
				ImportState:       true,
				ImportStateVerify: true,
				ImportStateIdFunc: func(s *terraform.State) (string, error) {
					rs, ok := s.RootModule().Resources["graviteeam_application.test"]
					if !ok {
						return "", fmt.Errorf("resource not found: graviteeam_application.test")
					}
					return rs.Primary.Attributes["domain_id"] + "/" + rs.Primary.Attributes["id"], nil
				},
				ImportStateVerifyIgnore: []string{"client_secret", "metadata_json"},
			},
			// Update: add mfa_settings and more redirect_uris
			{
				Config: acctest.ProviderConfig + `
resource "graviteeam_domain" "test" {
  name        = "test-acc-app"
  description = "Domain for application acceptance test"

  oidc {
    allow_localhost_redirect_uri   = true
    allow_http_scheme_redirect_uri = true
  }
  login_settings {}
}

resource "graviteeam_factor" "totp" {
  domain_id   = graviteeam_domain.test.id
  name        = "App Test TOTP"
  factor_type = "TOTP"
}

resource "graviteeam_application" "test" {
  domain_id   = graviteeam_domain.test.id
  name        = "Updated Test Application"
  type        = "BROWSER"
  description = "Updated acceptance test application"
  metadata_json = jsonencode({
    tenant = {
      id   = "tenant-b"
      name = "Tenant B"
    }
    owner = {
      team = "iam"
    }
  })

  factors = [graviteeam_factor.totp.id]

  oauth_settings {
    redirect_uris  = ["http://localhost:5000/auth", "http://localhost:5000/callback"]
    grant_types    = ["authorization_code"]
    response_types = ["code", "code id_token token", "code id_token", "code token"]
    scopes         = ["openid", "profile", "email"]
  }

  mfa_settings {
    enrollment = "OPTIONAL"
    challenge  = "REQUIRED"
  }

  settings_json = jsonencode({
    advanced = {
      skipConsent = true
    }
    oauth = {
      forcePKCE               = true
      tokenEndpointAuthMethod = "client_secret_post"
      tokenCustomClaims = [
        {
          claimName  = "tenant"
          claimValue = "terraform"
          tokenType  = "ACCESS_TOKEN"
        }
      ]
    }
  })
}
`,
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckResourceAttr("graviteeam_application.test", "name", "Updated Test Application"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "type", "BROWSER"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "description", "Updated acceptance test application"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "metadata_json", `{"owner":{"team":"iam"},"tenant":{"id":"tenant-b","name":"Tenant B"}}`),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.redirect_uris.#", "2"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.redirect_uris.1", "http://localhost:5000/callback"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.grant_types.#", "1"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "oauth_settings.response_types.#", "4"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "factors.#", "1"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "mfa_settings.enrollment", "OPTIONAL"),
					resource.TestCheckResourceAttr("graviteeam_application.test", "mfa_settings.challenge", "REQUIRED"),
				),
			},
		},
	})
}

func TestAccApplication_lightweightJWT(t *testing.T) {
	const resourceName = "graviteeam_application.test"

	resource.Test(t, resource.TestCase{
		ProtoV6ProviderFactories: acctest.TestAccProtoV6ProviderFactories,
		Steps: []resource.TestStep{
			{
				Config: lightweightJWTConfig(`
    lightweight_jwt_settings = {
      enabled                     = true
      allowed_access_token_claims = ["tenant"]
      allowed_id_token_claims     = ["email", "name"]
    }
`),
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.enabled", "true"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_access_token_claims.#", "1"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_access_token_claims.0", "tenant"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.#", "2"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.0", "email"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.1", "name"),
					checkLightweightJWTAPI(true, []string{"tenant"}, []string{"email", "name"}),
				),
			},
			{
				ResourceName:      resourceName,
				ImportState:       true,
				ImportStateVerify: true,
				ImportStateIdFunc: applicationImportID,
				ImportStateVerifyIgnore: []string{
					"client_secret",
				},
			},
			{
				Config: lightweightJWTConfig(`
    lightweight_jwt_settings = {
      enabled                     = false
      allowed_access_token_claims = ["permissions"]
      allowed_id_token_claims     = ["preferred_username"]
    }
`),
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.enabled", "false"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_access_token_claims.#", "1"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_access_token_claims.0", "permissions"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.#", "1"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.0", "preferred_username"),
					checkLightweightJWTAPI(false, []string{"permissions"}, []string{"preferred_username"}),
				),
			},
			{
				Config: lightweightJWTConfig(""),
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckNoResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.enabled"),
					resource.TestCheckNoResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_access_token_claims.#"),
					resource.TestCheckNoResourceAttr(resourceName, "oauth_settings.lightweight_jwt_settings.allowed_id_token_claims.#"),
					resource.TestCheckResourceAttr(resourceName, "oauth_settings.redirect_uris.#", "1"),
					checkLightweightJWTCleared(),
				),
			},
		},
	})
}

func lightweightJWTConfig(jwtBlock string) string {
	return acctest.ProviderConfig + `
resource "graviteeam_domain" "test" {
  name        = "test-acc-ljwt"
  description = "Domain for lightweight JWT acceptance test"

  oidc {
    allow_localhost_redirect_uri   = true
    allow_http_scheme_redirect_uri = true
  }
  login_settings {}
}

resource "graviteeam_application" "test" {
  domain_id   = graviteeam_domain.test.id
  name        = "Lightweight JWT Application"
  type        = "WEB"
  description = "Acceptance test for lightweight JWT"

  oauth_settings {
    redirect_uris  = ["http://localhost:5000/auth"]
    grant_types    = ["authorization_code"]
    response_types = ["code"]
    scopes         = ["openid", "email"]
` + jwtBlock + `
  }
}
`
}

func applicationImportID(s *terraform.State) (string, error) {
	rs, ok := s.RootModule().Resources["graviteeam_application.test"]
	if !ok {
		return "", fmt.Errorf("resource not found: graviteeam_application.test")
	}
	return rs.Primary.Attributes["domain_id"] + "/" + rs.Primary.Attributes["id"], nil
}

func checkLightweightJWTAPI(enabled bool, accessClaims, idClaims []string) resource.TestCheckFunc {
	return func(s *terraform.State) error {
		jwt, err := readLightweightJWTAPI(s)
		if err != nil {
			return err
		}
		if jwt == nil {
			return fmt.Errorf("lightweightJwtSettings missing from application")
		}
		if jwt["enabled"] != enabled {
			return fmt.Errorf("enabled = %#v, want %t", jwt["enabled"], enabled)
		}
		if err := equalClaimNames(jwt["allowedAccessTokenClaims"], accessClaims); err != nil {
			return fmt.Errorf("allowedAccessTokenClaims: %w", err)
		}
		if err := equalClaimNames(jwt["allowedIdTokenClaims"], idClaims); err != nil {
			return fmt.Errorf("allowedIdTokenClaims: %w", err)
		}
		return nil
	}
}

func checkLightweightJWTCleared() resource.TestCheckFunc {
	return func(s *terraform.State) error {
		jwt, err := readLightweightJWTAPI(s)
		if err != nil {
			return err
		}
		if jwt == nil {
			return nil
		}
		if enabled, ok := jwt["enabled"].(bool); ok && enabled {
			return fmt.Errorf("lightweight JWT still enabled: %#v", jwt)
		}
		if err := equalClaimNames(jwt["allowedAccessTokenClaims"], nil); err != nil {
			return fmt.Errorf("access claims were not cleared: %w; payload %#v", err, jwt)
		}
		if err := equalClaimNames(jwt["allowedIdTokenClaims"], nil); err != nil {
			return fmt.Errorf("id claims were not cleared: %w; payload %#v", err, jwt)
		}
		return nil
	}
}

func readLightweightJWTAPI(s *terraform.State) (map[string]interface{}, error) {
	rs, ok := s.RootModule().Resources["graviteeam_application.test"]
	if !ok {
		return nil, fmt.Errorf("resource not found: graviteeam_application.test")
	}
	api := client.New("http://localhost:8093", "admin", "adminadmin", "DEFAULT", "DEFAULT")
	app, err := api.GetApplication(context.Background(), rs.Primary.Attributes["domain_id"], rs.Primary.Attributes["id"])
	if err != nil {
		return nil, err
	}
	settings, _ := app["settings"].(map[string]interface{})
	oauth, _ := settings["oauth"].(map[string]interface{})
	raw, exists := oauth["lightweightJwtSettings"]
	if !exists || raw == nil {
		return nil, nil
	}
	jwt, ok := raw.(map[string]interface{})
	if !ok {
		return nil, fmt.Errorf("lightweightJwtSettings = %#v", raw)
	}
	return jwt, nil
}

func equalClaimNames(raw interface{}, want []string) error {
	if raw == nil {
		if len(want) == 0 {
			return nil
		}
		return fmt.Errorf("got null, want %#v", want)
	}
	values, ok := raw.([]interface{})
	if !ok {
		return fmt.Errorf("got %#v", raw)
	}
	got := make([]string, len(values))
	for i, value := range values {
		text, ok := value.(string)
		if !ok {
			return fmt.Errorf("claim %d = %#v", i, value)
		}
		got[i] = text
	}
	if want == nil {
		want = []string{}
	}
	if !reflect.DeepEqual(got, want) {
		return fmt.Errorf("got %#v, want %#v", got, want)
	}
	return nil
}
