package vkidoauth

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
	"testing"
)

func TestRefreshDocumentedWireAndNoSecretResponse(t *testing.T) {
	m := newFixture(t)
	var last string
	m.client.Transport = roundtrip(func(r *http.Request) (*http.Response, error) {
		q := r.URL.Query()
		if r.URL.Scheme != "https" || r.URL.Host != "id.vk.com" || r.URL.Path != "/oauth2/auth" || r.Method != "POST" ||
			q.Get("grant_type") != "refresh_token" || q.Get("device_id") != "fake-device" ||
			q.Get("client_id") != "123456" || q.Get("redirect_uri") != m.config.RedirectURI || len(q.Get("state")) != 43 ||
			q.Get("state") == last || q.Has("refresh_token") || q.Has("code_verifier") {
			t.Fatal("incorrect refresh request")
		}
		last = q.Get("state")
		if err := r.ParseForm(); err != nil || r.PostForm.Get("refresh_token") != "fake-refresh" {
			t.Fatal("missing refresh token in POST body")
		}
		return response(200, fmt.Sprintf(`{"access_token":"fake-access","refresh_token":"fake-rotated","expires_in":3600,"state":%q}`, last)), nil
	})
	for i := 0; i < 2; i++ {
		v, e := m.Refresh(context.Background(), "fake-refresh", "fake-device")
		if e != nil || v.DeviceID != "fake-device" || v.RefreshToken != "fake-rotated" || v.AccessToken != "fake-access" || v.ExpiresIn != 3600 {
			t.Fatal("invalid refresh result")
		}
		b, _ := json.Marshal(v)
		if strings.Contains(string(b), "fake-") {
			t.Fatal("JSON leaks sensitive fields")
		}
	}
}
func TestRefreshBadResponseFailClosed(t *testing.T) {
	for _, mode := range []string{"state", "expiry", "oversize", "http", "transport", "invalid input"} {
		t.Run(mode, func(t *testing.T) {
			m := newFixture(t)
			m.client.Transport = roundtrip(func(r *http.Request) (*http.Response, error) {
				state := r.URL.Query().Get("state")
				exp := 3600
				switch mode {
				case "state":
					state = "not-the-request-state"
				case "expiry":
					exp = 0
				case "oversize":
					return response(200, strings.Repeat("secret", 12000)), nil
				case "http":
					return response(302, "secret"), nil
				case "transport":
					return nil, fmt.Errorf("secret")
				case "invalid input":
					t.Fatal("unexpected egress")
				}
				return response(200, fmt.Sprintf(`{"access_token":"secret","expires_in":%d,"state":%q}`, exp, state)), nil
			})
			input := "fake-refresh"
			if mode == "invalid input" {
				input = "space inside"
			}
			v, e := m.Refresh(context.Background(), input, "fake-device")
			if e == nil || strings.Contains(e.Error(), "secret") || v.AccessToken != "" || v.RefreshToken != "" {
				t.Fatal("refresh must fail closed with generic error")
			}
		})
	}
}
