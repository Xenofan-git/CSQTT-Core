package main

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	libs "lalune-desktop/Libs"
	"lalune-desktop/vkidoauth"
)

func TestVKAutoConfigHTTP(t *testing.T) {
	m, owner := browserFixture(t)
	m.autoDir = filepath.Join(t.TempDir(), "state")
	r0 := httptest.NewRequest("GET", "https://host-header.test/", nil)
	key := panelSessionStorageKey(r0, owner)
	m.auth.sessions[key] = time.Now().Add(time.Hour)
	call := func(method, path, body string, tls, auth, same bool) *httptest.ResponseRecorder {
		base := "https://host-header.test"
		if !tls {
			base = "http://host-header.test"
		}
		r := httptest.NewRequest(method, base+path, strings.NewReader(body))
		r.RemoteAddr = "127.0.0.1:1234"
		if auth {
			r.AddCookie(&http.Cookie{Name: panelSessionCookie(r), Value: owner})
		}
		if same {
			r.Header.Set("Origin", base)
		} else {
			r.Header.Set("Origin", "https://evil.test")
		}
		r.Header.Set("X-Forwarded-Host", "injected.test")
		w := httptest.NewRecorder()
		m.handleVKAutoConfig(w, r)
		return w
	}
	path := "/vk/auto-config"
	if w := call("GET", path, "", true, false, true); w.Code != 401 {
		t.Fatal(w.Code)
	}
	if w := call("POST", path, `{}`, true, true, false); w.Code != 403 {
		t.Fatal(w.Code)
	}
	if w := call("POST", path, `{"clientId":"oops"}`, true, true, true); w.Code != 400 {
		t.Fatal(w.Code)
	}
	if w := call("POST", path, `{"clientId":"123","origin":"https://panel.test@evil.test"}`, true, true, true); w.Code != 400 {
		t.Fatal(w.Code)
	}
	if w := call("POST", path+"?account=2", `{}`, true, true, true); w.Code != 409 {
		t.Fatal(w.Code)
	}
	if w := call("POST", path, `{"clientId":"123456","origin":"https://Panel.TEST:443/"}`, true, true, true); w.Code != 200 || !strings.Contains(w.Body.String(), "https://panel.test/api/vk/auto/callback") {
		t.Fatal(w.Code, w.Body.String())
	}
	n := newVKBrowserManager(m.auth, nil)
	n.autoDir = m.autoDir
	st, e := n.readVKAuto()
	if e != nil || st.ClientID != "123456" || st.Origin != "https://panel.test" {
		t.Fatal(e)
	}
	f, e := os.Stat(filepath.Join(m.autoDir, "session.json"))
	if e != nil || f.Mode().Perm() != 0600 {
		t.Fatal("state permissions", e)
	}
	if e = os.Chmod(filepath.Join(m.autoDir, "session.json"), 0644); e != nil {
		t.Fatal(e)
	}
	if _, e = n.readVKAuto(); e == nil {
		t.Fatal("unsafe permissions accepted")
	}
}

func TestVKAutoBrowserFixtureIsolationAndCancellation(t *testing.T) {
	t.Setenv("HOME", t.TempDir())
	a := libs.NewAppCore()
	a.Startup(context.Background())
	m, owner := browserFixture(t)
	m.core = a
	m.autoDir = filepath.Join(t.TempDir(), "state")
	if _, e := m.beginForAction(owner, "autoVk", "auto-authorize", "1"); e == nil {
		t.Fatal("unconfigured allowed")
	}
	if e := m.writeVKAuto(vkAutoState{vkAutoSettings: vkAutoSettings{ClientID: "123456", Origin: "https://panel.test"}}); e != nil {
		t.Fatal(e)
	}
	for _, slot := range []int{1, 2} {
		if _, e := a.SelectVKAccount(slot, slot == 2); e != nil {
			t.Fatal(e)
		}
		m.run = func(ctx context.Context, s *vkBrowserSession, authURL string, ch chan<- vkBrowserEvent) error {
			u, e := url.Parse(authURL)
			if e != nil || u.Host != "id.vk.com" || u.Query().Get("redirect_uri") != "https://panel.test/api/vk/auto/callback" {
				t.Error("wrong OAuth initiation")
			}
			ch <- vkBrowserEvent{Event: "ready"}
			ch <- vkBrowserEvent{Event: "authorization_started"}
			ch <- vkBrowserEvent{Event: "callback", Query: url.Values{"state": {u.Query().Get("state")}, "code": {"synthetic-code"}, "device_id": {"synthetic-device"}}.Encode()}
			<-ctx.Done()
			return nil
		}
		m.autoComplete = func(ctx context.Context, _ *vkidoauth.Manager, o string, q url.Values) (vkidoauth.Result, error) {
			if o != owner || q.Get("code") != "synthetic-code" {
				t.Error("callback not owner-bound")
			}
			return vkidoauth.Result{AccessToken: strings.Repeat(string(rune('a'+slot)), 24), ExpiresIn: 3600, RefreshToken: "fixture-refresh", DeviceID: "fixture-device", UserID: int64(100 + slot)}, nil
		}
		if _, e := m.beginForAction(owner, "autoVk", "auto-authorize"); e != nil {
			t.Fatal(e)
		}
		<-m.active.done
		if m.active.State != "success" || m.active.ManualCopyReady {
			t.Fatal("failure or exposed token", m.active.State)
		}
	}
	st, e := m.readVKAuto()
	if e != nil || len(st.Accounts) != 2 || st.Accounts[1].Value == st.Accounts[2].Value {
		t.Fatal("account isolation", e)
	}
	view, _ := json.Marshal(m.vkAutoStatus(st, 2))
	if strings.Contains(string(view), st.Accounts[2].Value) || strings.Contains(string(view), "fixture-refresh") || strings.Contains(string(view), "fixture-device") || m.vkAutoStatus(st, 2).CallsVerified || m.vkAutoStatus(st, 2).TransportVerified {
		t.Fatal("public status unsafe")
	}
	m.autoComplete = func(context.Context, *vkidoauth.Manager, string, url.Values) (vkidoauth.Result, error) {
		return vkidoauth.Result{AccessToken: "fixture-mismatched-identity", ExpiresIn: 3600, UserID: 999}, nil
	}
	if _, e := m.beginForAction(owner, "autoVk", "auto-authorize"); e != nil {
		t.Fatal(e)
	}
	<-m.active.done
	check, e := m.readVKAuto()
	if e != nil || m.active.State != "error" || check.Accounts[2] != st.Accounts[2] {
		t.Fatal("mismatched provider identity changed slot")
	}
	m.autoComplete = func(context.Context, *vkidoauth.Manager, string, url.Values) (vkidoauth.Result, error) {
		return vkidoauth.Result{}, errors.New("secret-like provider details")
	}
	if _, e = m.beginForAction(owner, "autoVk", "auto-authorize"); e != nil {
		t.Fatal(e)
	}
	<-m.active.done
	after, e := m.readVKAuto()
	if e != nil || after.Accounts[2] != st.Accounts[2] || strings.Contains(m.active.Message, "secret-like") {
		t.Fatal("failed exchange modified previous state or exposed provider error")
	}
	started := make(chan struct{})
	m.autoComplete = func(ctx context.Context, _ *vkidoauth.Manager, _ string, _ url.Values) (vkidoauth.Result, error) {
		close(started)
		<-ctx.Done()
		return vkidoauth.Result{AccessToken: "fixture-replacement-token", ExpiresIn: 1800, UserID: 102}, nil
	}
	b, e := m.beginForAction(owner, "autoVk", "auto-authorize")
	if e != nil {
		t.Fatal(e)
	}
	<-started
	if _, e = m.beginForAction(owner, "autoVk", "auto-authorize"); e == nil {
		t.Fatal("overlapping authorization")
	}
	if m.stop("other-owner", b.ID) || !m.stop(owner, b.ID) {
		t.Fatal("cancel ownership")
	}
	<-m.active.done
	after, e = m.readVKAuto()
	if e != nil || after.Accounts[2] != st.Accounts[2] {
		t.Fatal("canceled exchange replaced token")
	}
	if _, e = m.beginForAction(owner, "manual", "auto-authorize"); e == nil {
		t.Fatal("wrong mode accepted")
	}
}

func TestVKAutoRefreshAndLocalRemoval(t *testing.T) {
	m, owner := browserFixture(t)
	m.autoDir = filepath.Join(t.TempDir(), "state")
	initial := vkAutoCredential{Value: "fixture-previous-access-token", RefreshToken: "fixture-previous-refresh", DeviceID: "fixture-device", Expires: time.Now().Add(-time.Hour), UserID: 101}
	if e := m.writeVKAuto(vkAutoState{vkAutoSettings: vkAutoSettings{ClientID: "123456", Origin: "https://panel.test"}, Accounts: map[int]vkAutoCredential{1: initial, 2: initial}}); e != nil {
		t.Fatal(e)
	}
	call := func(h http.HandlerFunc, path, body string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("POST", "https://panel.test"+path, strings.NewReader(body))
		r.RemoteAddr = "127.0.0.1:1"
		r.Header.Set("Origin", "https://panel.test")
		r.AddCookie(&http.Cookie{Name: panelSessionCookie(r), Value: owner})
		m.auth.sessions[panelSessionStorageKey(r, owner)] = time.Now().Add(time.Hour)
		w := httptest.NewRecorder()
		h(w, r)
		return w
	}
	m.autoRefresh = func(_ context.Context, _ *vkidoauth.Manager, refresh, device string) (vkidoauth.Result, error) {
		if refresh != initial.RefreshToken || device != initial.DeviceID {
			t.Error("wrong account refresh")
		}
		return vkidoauth.Result{AccessToken: "fixture-rotated-access-token", ExpiresIn: 3600, RefreshToken: "fixture-rotated-refresh", UserID: 101}, nil
	}
	if w := call(m.handleVKAutoRefresh, "/vk/auto-refresh", ""); w.Code != 200 || strings.Contains(w.Body.String(), "fixture-rotated") {
		t.Fatal(w.Code)
	}
	st, e := m.readVKAuto()
	if e != nil || st.Accounts[1].RefreshToken != "fixture-rotated-refresh" || st.Accounts[2].RefreshToken != initial.RefreshToken {
		t.Fatal("rotation failed", e)
	}
	if w := call(m.handleVKAutoConfig, "/vk/auto-config", `{"remove":true}`); w.Code != 200 {
		t.Fatal(w.Code)
	}
	st, e = m.readVKAuto()
	if e != nil || len(st.Accounts) != 1 || st.Accounts[2].Value != initial.Value {
		t.Fatal("removal affected another account", e)
	}
	if w := call(m.handleVKAutoConfig, "/vk/auto-config", `{"clientId":"123457","origin":"https://panel.test"}`); w.Code != 409 {
		t.Fatal("changed credentials underneath saved login", w.Code)
	}
}
