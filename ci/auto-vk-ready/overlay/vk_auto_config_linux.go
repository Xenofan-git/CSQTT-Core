package main

import (
	"context"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"

	"lalune-desktop/vkidoauth"
)

const vkAutoCallbackPath = "/api/vk/auto/callback"

var vkAutoHostname = regexp.MustCompile(`^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$`)
var vkAutoClientID = regexp.MustCompile(`^[1-9][0-9]{0,19}$`)
var errVKAutoState = errors.New("Защищённое хранилище Auto VK недоступно")

type vkAutoSettings struct {
	ClientID string `json:"clientId"`
	Origin   string `json:"origin"`
}
type vkAutoCredential struct {
	Value        string    `json:"value"`
	Expires      time.Time `json:"expires"`
	RefreshToken string    `json:"refreshToken,omitempty"`
	DeviceID     string    `json:"deviceId,omitempty"`
	UserID       int64     `json:"userId"`
}
type vkAutoState struct {
	vkAutoSettings
	Accounts map[int]vkAutoCredential `json:"accounts,omitempty"`
}
type vkAutoStatus struct {
	ClientID      string `json:"clientId"`
	Origin        string `json:"origin"`
	RedirectURI   string `json:"redirectURI"`
	Stage         string `json:"stage"`
	Reason        string `json:"reason"`
	Account       int    `json:"account"`
	CanAuthorize  bool   `json:"canAuthorize"`
	HasLocalToken bool   `json:"hasLocalToken"`
	CanRefresh    bool   `json:"canRefresh"`
	// These are intentionally independent of VK ID login.
	CallsVerified     bool `json:"callsVerified"`
	TransportVerified bool `json:"transportVerified"`
}

// Do not derive the callback from Host, Origin or forwarded headers.
func checkVKAutoSettings(s vkAutoSettings) (vkAutoSettings, error) {
	s.ClientID = strings.TrimSpace(s.ClientID)
	s.Origin = strings.TrimSpace(s.Origin)
	if s.ClientID != "" && !vkAutoClientID.MatchString(s.ClientID) {
		return s, errors.New("Укажите числовой Client ID собственного приложения")
	}
	if s.Origin == "" {
		return s, nil
	}
	u, err := url.Parse(s.Origin)
	if err != nil || len(s.Origin) > 253 || u.Scheme != "https" || u.User != nil || u.Host == "" || (u.Path != "" && u.Path != "/") || u.RawPath != "" || u.ForceQuery || u.RawQuery != "" || u.Fragment != "" || strings.ContainsAny(s.Origin, "#%\\") {
		return s, errors.New("Укажите доверенный HTTPS-адрес панели без пути, параметров и логина")
	}
	host := strings.ToLower(u.Hostname())
	if net.ParseIP(host) != nil || !strings.Contains(host, ".") || strings.HasSuffix(host, ".localhost") || strings.HasSuffix(host, ".local") {
		return s, errors.New("Укажите DNS-имя для зарегистрированного HTTPS-адреса возврата")
	}
	for _, l := range strings.Split(host, ".") {
		if !vkAutoHostname.MatchString(l) {
			return s, errors.New("Некорректное DNS-имя")
		}
	}
	if p := u.Port(); p != "" {
		n, e := strconv.Atoi(p)
		if e != nil || n < 1 || n > 65535 {
			return s, errors.New("Некорректный HTTPS-порт")
		}
		if n != 443 {
			host = net.JoinHostPort(host, strconv.Itoa(n))
		}
	} else if strings.Contains(u.Host, ":") {
		return s, errors.New("Некорректный HTTPS-порт")
	}
	s.Origin = "https://" + host
	return s, nil
}

func (m *vkBrowserManager) vkAutoRoot(create bool) (*os.Root, error) {
	if !filepath.IsAbs(m.autoDir) {
		return nil, errVKAutoState
	}
	if create {
		if err := os.Mkdir(m.autoDir, 0700); err != nil && !errors.Is(err, os.ErrExist) {
			return nil, errVKAutoState
		}
	}
	// Disallow a symlink/private-directory replacement. Data parent is the
	// controller's existing owner-managed application directory.
	info, e := os.Lstat(m.autoDir)
	if errors.Is(e, os.ErrNotExist) && !create {
		return nil, os.ErrNotExist
	}
	if e != nil || !info.IsDir() || info.Mode().Perm() != 0700 {
		return nil, errVKAutoState
	}
	root, e := os.OpenRoot(m.autoDir)
	if e != nil {
		return nil, errVKAutoState
	}
	return root, nil
}

func (m *vkBrowserManager) readVKAuto() (vkAutoState, error) {
	var st vkAutoState
	root, e := m.vkAutoRoot(false)
	if errors.Is(e, os.ErrNotExist) {
		return st, nil
	}
	if e != nil {
		return st, e
	}
	defer root.Close()
	info, e := root.Lstat("session.json")
	if errors.Is(e, os.ErrNotExist) {
		return st, nil
	}
	if e != nil || !info.Mode().IsRegular() || info.Mode().Perm() != 0600 || info.Size() > 65536 {
		return st, errVKAutoState
	}
	f, e := root.Open("session.json")
	if e != nil {
		return st, errVKAutoState
	}
	defer f.Close()
	d := json.NewDecoder(io.LimitReader(f, 65537))
	d.DisallowUnknownFields()
	if d.Decode(&st) != nil || d.Decode(new(any)) != io.EOF {
		return vkAutoState{}, errVKAutoState
	}
	s, e := checkVKAutoSettings(st.vkAutoSettings)
	if e != nil || s != st.vkAutoSettings {
		return vkAutoState{}, errVKAutoState
	}
	for slot := range st.Accounts {
		if slot != 1 && slot != 2 {
			return vkAutoState{}, errVKAutoState
		}
	}
	return st, nil
}

func (m *vkBrowserManager) writeVKAuto(st vkAutoState) error {
	root, e := m.vkAutoRoot(true)
	if e != nil {
		return e
	}
	defer root.Close()
	var rnd [18]byte
	if _, e := rand.Read(rnd[:]); e != nil {
		return errVKAutoState
	}
	tmp := fmt.Sprintf(".save-%x", rnd)
	f, e := root.OpenFile(tmp, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if e != nil {
		return errVKAutoState
	}
	defer root.Remove(tmp)
	if e = json.NewEncoder(f).Encode(st); e != nil {
		f.Close()
		return errVKAutoState
	}
	if e = f.Sync(); e != nil {
		f.Close()
		return errVKAutoState
	}
	if e = f.Close(); e != nil {
		return errVKAutoState
	}
	if e = root.Rename(tmp, "session.json"); e != nil {
		return errVKAutoState
	}
	return nil
}

func (m *vkBrowserManager) vkAutoStatus(st vkAutoState, slot int) vkAutoStatus {
	v := vkAutoStatus{ClientID: st.ClientID, Origin: st.Origin, Account: slot, Stage: "unconfigured", Reason: "Укажите Client ID своего приложения и доверенный HTTPS-адрес возврата."}
	if st.Origin != "" {
		v.RedirectURI = st.Origin + vkAutoCallbackPath
	}
	if st.ClientID != "" && st.Origin != "" {
		v.CanAuthorize = true
		v.Stage = "configured"
		v.Reason = "Настройки проверены локально. Вход VK ещё не подтверждён."
	}
	token, exists := st.Accounts[slot]
	v.HasLocalToken = exists
	v.CanRefresh = exists && token.RefreshToken != "" && token.DeviceID != "" && !m.autoRefreshing && time.Until(token.Expires) <= 5*time.Minute
	if exists {
		if time.Now().Before(token.Expires) {
			v.Stage = "permission-unverified"
			v.Reason = "Вход подтверждён. Разрешение на Calls API и работа туннеля не подтверждены."
		} else {
			v.Stage = "expired"
			v.Reason = "Срок действия токена истёк. Повторите вход."
		}
	}
	if m.active != nil && m.active.Action == "auto-authorize" && m.active.Account == slot {
		switch m.active.State {
		case "starting", "ready":
			v.Stage = "authorizing"
			v.Reason = "Завершите вход в окне VK."
		case "error":
			if !exists {
				v.Stage = "error"
				v.Reason = m.active.Message
			}
		}
	}
	return v
}

func (m *vkBrowserManager) handleVKAutoConfig(w http.ResponseWriter, r *http.Request) {
	fail := func(code int, msg string) { w.WriteHeader(code); writeJSON(w, map[string]string{"error": msg}) }
	panelSecurityHeaders(w)
	if !m.auth.sessionOK(r) {
		fail(401, "Требуется вход в панель")
		return
	}
	if r.TLS == nil || !privateClient(r) {
		fail(403, "Откройте защищённую HTTPS-панель в локальной сети")
		return
	}
	if r.Method != http.MethodGet && r.Method != http.MethodPost {
		w.Header().Set("Allow", "GET, POST")
		fail(405, "Недопустимый метод")
		return
	}
	if r.Method == http.MethodPost && !panelSameOrigin(r) {
		fail(403, "Запрос должен исходить из панели")
		return
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	var expected []string
	if r.Method == http.MethodPost {
		expected = []string{r.URL.Query().Get("account")}
	}
	slot, e := m.accountSlot(expected)
	if e != nil {
		fail(409, "Активный аккаунт изменился")
		return
	}
	st, e := m.readVKAuto()
	if e != nil {
		fail(503, e.Error())
		return
	}
	if r.Method == http.MethodPost {
		if m.autoRefreshing {
			fail(409, "Дождитесь обновления токена")
			return
		}
		if m.active != nil {
			select {
			case <-m.active.done:
			default:
				fail(409, "Сначала закройте окно VK")
				return
			}
		}
		var in struct {
			vkAutoSettings
			Remove bool `json:"remove"`
		}
		d := json.NewDecoder(http.MaxBytesReader(w, r.Body, 2048))
		d.DisallowUnknownFields()
		if d.Decode(&in) != nil || d.Decode(new(any)) != io.EOF {
			fail(400, "Некорректные настройки")
			return
		}
		if in.Remove {
			if in.ClientID != "" || in.Origin != "" {
				fail(400, "Некорректная операция")
				return
			}
			delete(st.Accounts, slot)
		} else {
			s, e := checkVKAutoSettings(in.vkAutoSettings)
			if e != nil {
				fail(400, e.Error())
				return
			}
			if s != st.vkAutoSettings && len(st.Accounts) > 0 {
				fail(409, "Перед сменой приложения удалите локальные данные входа для обоих аккаунтов")
				return
			}
			st.vkAutoSettings = s
		}
		if e = m.writeVKAuto(st); e != nil {
			fail(503, e.Error())
			return
		}
		if m.active != nil && m.active.Action == "auto-authorize" {
			m.active = nil
		}
	}
	writeJSON(w, m.vkAutoStatus(st, slot))
}

func (m *vkBrowserManager) newVKAutoFlow(slot int) (*vkidoauth.Manager, string, error) {
	st, e := m.readVKAuto()
	if e != nil {
		return nil, "", e
	}
	if st.ClientID == "" || st.Origin == "" {
		return nil, "", errors.New("Приложение не настроено. Укажите Client ID и HTTPS-адрес возврата.")
	}
	redirect := st.Origin + vkAutoCallbackPath
	factory := m.autoOAuthNew
	if factory == nil {
		factory = vkidoauth.New
	}
	manager, e := factory(vkidoauth.Config{ClientID: st.ClientID, RedirectURI: redirect})
	if e != nil {
		return nil, "", errors.New("Настройки OAuth не подтверждены")
	}
	return manager, redirect, nil
}

func (m *vkBrowserManager) saveVKAutoResult(ctx context.Context, s *vkBrowserSession, result vkidoauth.Result) bool {
	if result.UserID <= 0 || result.ExpiresIn <= 0 || result.ExpiresIn > 365*24*3600 || len(result.AccessToken) < 20 || len(result.AccessToken) > 4096 || strings.ContainsAny(result.AccessToken, " \r\n\t") {
		return false
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.active != s || ctx.Err() != nil || s.State != "ready" || !m.ownerValid(s.owner) {
		return false
	}
	slot, e := m.accountSlot([]string{strconv.Itoa(s.Account)})
	if e != nil {
		return false
	}
	st, e := m.readVKAuto()
	if e != nil {
		return false
	}
	if st.Accounts == nil {
		st.Accounts = make(map[int]vkAutoCredential)
	}
	if old, exists := st.Accounts[slot]; exists && old.UserID != result.UserID {
		return false
	}
	st.Accounts[slot] = vkAutoCredential{Value: result.AccessToken, Expires: time.Now().Add(time.Duration(result.ExpiresIn) * time.Second), RefreshToken: result.RefreshToken, DeviceID: result.DeviceID, UserID: result.UserID}
	if e = m.writeVKAuto(st); e != nil {
		return false
	}
	s.State = "success"
	s.Message = "Вход подтверждён. Разрешение на Calls API и работа туннеля не подтверждены."
	return true
}

// Refresh is explicitly requested, at most one exchange, and never starts a
// transport. Failed or canceled exchange leaves the previous local entry.
func (m *vkBrowserManager) handleVKAutoRefresh(w http.ResponseWriter, r *http.Request) {
	fail := func(code int, msg string) { w.WriteHeader(code); writeJSON(w, map[string]string{"error": msg}) }
	panelSecurityHeaders(w)
	if !m.auth.sessionOK(r) {
		fail(401, "Требуется вход в панель")
		return
	}
	if r.TLS == nil || !privateClient(r) || !panelSameOrigin(r) {
		fail(403, "Требуется HTTPS и запрос из панели")
		return
	}
	if !method(w, r, http.MethodPost) {
		return
	}
	cookie, e := r.Cookie(panelSessionCookie(r))
	if e != nil {
		fail(401, "Требуется вход в панель")
		return
	}
	owner := panelSessionStorageKey(r, cookie.Value)
	m.mu.Lock()
	if m.autoRefreshing {
		m.mu.Unlock()
		fail(409, "Обновление уже выполняется")
		return
	}
	if m.active != nil {
		select {
		case <-m.active.done:
		default:
			m.mu.Unlock()
			fail(409, "Сначала закройте окно VK")
			return
		}
	}
	slot, e := m.accountSlot([]string{r.URL.Query().Get("account")})
	if e != nil {
		m.mu.Unlock()
		fail(409, "Активный аккаунт изменился")
		return
	}
	st, e := m.readVKAuto()
	if e != nil {
		m.mu.Unlock()
		fail(503, e.Error())
		return
	}
	old := st.Accounts[slot]
	if old.RefreshToken == "" || old.DeviceID == "" || time.Until(old.Expires) > 5*time.Minute {
		m.mu.Unlock()
		fail(409, "Обновление недоступно. При необходимости повторите вход.")
		return
	}
	manager, _, e := m.newVKAutoFlow(slot)
	if e != nil {
		m.mu.Unlock()
		fail(409, "Настройки OAuth не подтверждены")
		return
	}
	m.autoRefreshing = true
	m.mu.Unlock()
	ctx, cancel := context.WithTimeout(r.Context(), 15*time.Second)
	defer cancel()
	var result vkidoauth.Result
	if m.autoRefresh != nil {
		result, e = m.autoRefresh(ctx, manager, old.RefreshToken, old.DeviceID)
	} else {
		result, e = manager.Refresh(ctx, old.RefreshToken, old.DeviceID)
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.autoRefreshing = false
	current, e2 := m.readVKAuto()
	nextSlot, e3 := m.accountSlot([]string{strconv.Itoa(slot)})
	if e != nil || e2 != nil || e3 != nil || nextSlot != slot || !m.ownerValid(owner) || ctx.Err() != nil || current.vkAutoSettings != st.vkAutoSettings || current.Accounts[slot] != old || result.UserID <= 0 || result.UserID != old.UserID ||
		result.ExpiresIn <= 0 || result.ExpiresIn > 365*24*3600 || len(result.AccessToken) < 20 || len(result.AccessToken) > 4096 || strings.ContainsAny(result.AccessToken, " \r\n\t") {
		fail(409, "Обновление VK не подтверждено. Прежние данные сохранены.")
		return
	}
	refresh := result.RefreshToken
	// VK only replaces refresh credentials if it returns a new one.
	if refresh == "" {
		refresh = old.RefreshToken
	}
	current.Accounts[slot] = vkAutoCredential{Value: result.AccessToken, Expires: time.Now().Add(time.Duration(result.ExpiresIn) * time.Second), RefreshToken: refresh, DeviceID: old.DeviceID, UserID: old.UserID}
	if e = m.writeVKAuto(current); e != nil {
		fail(503, e.Error())
		return
	}
	writeJSON(w, m.vkAutoStatus(current, slot))
}
