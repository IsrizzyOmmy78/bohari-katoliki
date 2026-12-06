/* Bohari Katoliki - frontend <-> Django REST API integration.
   Loaded after the original inline scripts and overrides demo handlers. */
(function () {
  "use strict";

  var TOKEN_KEY = "bk_token";
  var USER_KEY = "bk_user";
  var CART_KEY = "bk_cart";
  var WA_NUMBER = "{{ whatsapp_number }}";

  function getToken() {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch (e) {
      return null;
    }
  }

  function getStoredUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch (e) {
      return null;
    }
  }

  function setSession(token, user) {
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token);
      if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch (e) {}
  }

  function clearSession() {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    } catch (e) {}
  }

  function errorMessage(data) {
    if (!data) return "Hitilafu imetokea. Tafadhali jaribu tena.";
    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.message) return data.message;
    if (Array.isArray(data)) return data.join(" ");
    var parts = [];
    for (var key in data) {
      if (!Object.prototype.hasOwnProperty.call(data, key)) continue;
      var val = data[key];
      if (Array.isArray(val)) val = val.join(" ");
      if (val && typeof val === "object") val = JSON.stringify(val);
      parts.push(val);
    }
    return parts.join("\n") || "Hitilafu imetokea. Tafadhali jaribu tena.";
  }

  function api(path, options) {
    options = options || {};
    var headers = Object.assign(
      { "Content-Type": "application/json" },
      options.headers || {}
    );
    var token = getToken();
    if (token) headers["Authorization"] = "Token " + token;
    return fetch(path, {
      method: options.method || "GET",
      headers: headers,
      body: options.body,
    }).then(function (res) {
      return res
        .text()
        .then(function (text) {
          var data = null;
          if (text) {
            try {
              data = JSON.parse(text);
            } catch (e) {
              data = text;
            }
          }
          if (!res.ok) {
            if (res.status === 401) clearSession();
            var err = new Error(errorMessage(data));
            err.status = res.status;
            err.data = data;
            throw err;
          }
          return data;
        });
    });
  }
  window.bkApi = api;

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function moneyFmt(value) {
    return "TZS " + Number(value || 0).toLocaleString("en-TZ");
  }

  /* ------------------------------------------------------------------ */
  /* Auth modal                                                          */
  /* ------------------------------------------------------------------ */
  var signModal = document.getElementById("signModal");
  var authCard = signModal ? signModal.querySelector(".modal-card") : null;

  if (authCard) {
    authCard.innerHTML =
      '<button class="close" onclick="closeModal(\'signModal\')" aria-label="Funga">&times;</button>' +
      '<div class="auth-head"><h2 id="authTitle">Karibu Bohari Katoliki</h2>' +
      '<p class="hint" id="authSubtitle">Ingia au fungua akaunti. Huhitaji akaunti ili kuagiza.</p></div>' +
      '<div id="authError" class="auth-msg auth-error" hidden></div>' +
      '<div id="authLoggedOut">' +
      '<div class="auth-tabs">' +
      '<button type="button" class="auth-tab active" data-tab="login">Ingia</button>' +
      '<button type="button" class="auth-tab" data-tab="register">Fungua akaunti</button>' +
      "</div>" +
      '<form id="loginForm" autocomplete="on">' +
      "<label>Barua pepe au namba ya simu</label>" +
      '<input id="loginId" required placeholder="Mfano: jina@barua.com au +255..." autocomplete="username">' +
      "<label>Nenosiri</label>" +
      '<input id="loginPassword" type="password" required minlength="6" placeholder="Weka nenosiri" autocomplete="current-password">' +
      '<button class="primary" type="submit">Ingia</button>' +
      "</form>" +
      '<form id="registerForm" hidden autocomplete="on">' +
      "<label>Jina kamili</label>" +
      '<input id="regName" required placeholder="Jina lako kamili" autocomplete="name">' +
      "<label>Barua pepe</label>" +
      '<input id="regEmail" type="email" required placeholder="jina@barua.com" autocomplete="email">' +
      "<label>Namba ya simu</label>" +
      '<input id="regPhone" type="tel" required placeholder="Mfano: 0712 345 678" autocomplete="tel">' +
      "<label>Nenosiri</label>" +
      '<input id="regPassword" type="password" required minlength="6" placeholder="Angalau herufi 6" autocomplete="new-password">' +
      "<label>Rudia nenosiri</label>" +
      '<input id="regPassword2" type="password" required minlength="6" placeholder="Rudia nenosiri" autocomplete="new-password">' +
      '<button class="primary" type="submit">Fungua akaunti</button>' +
      "</form>" +
      "</div>" +
      '<div id="authLoggedIn" hidden>' +
      '<p class="hint">Umeingia kama <b id="authName"></b></p>' +
      '<form id="profileForm">' +
      "<label>Jina kamili</label>" +
      '<input id="pfName" required>' +
      "<label>Barua pepe</label>" +
      '<input id="pfEmail" type="email" required>' +
      "<label>Namba ya simu</label>" +
      '<input id="pfPhone">' +
      "<label>Mkoa / Mji</label>" +
      '<input id="pfCity">' +
      "<label>Anwani</label>" +
      '<input id="pfAddress">' +
      '<button class="primary" type="submit">Hifadhi taarifa</button>' +
      "</form>" +
      '<details class="auth-section"><summary>Badilisha nenosiri</summary>' +
      '<form id="passwordForm">' +
      "<label>Nenosiri la sasa</label>" +
      '<input id="oldPw" type="password" required>' +
      "<label>Nenosiri jipya</label>" +
      '<input id="newPw" type="password" required minlength="6">' +
      "<label>Rudia nenosiri jipya</label>" +
      '<input id="newPw2" type="password" required minlength="6">' +
      '<button class="primary" type="submit">Badilisha nenosiri</button>' +
      "</form></details>" +
      '<details class="auth-section" id="ordersBox"><summary>Oda zangu</summary>' +
      '<div id="ordersList" class="auth-orders"><p class="hint">Bonyeza kuona oda zako.</p></div>' +
      "</details>" +
      '<button type="button" class="primary auth-logout" id="logoutBtn">Toka</button>' +
      "</div>";
  }

  function authError(message, ok) {
    var box = document.getElementById("authError");
    if (!box) return;
    box.hidden = false;
    box.textContent = message;
    box.className = "auth-msg " + (ok ? "auth-success" : "auth-error");
  }

  function clearAuthError() {
    var box = document.getElementById("authError");
    if (box) box.hidden = true;
  }

  function setTab(tab) {
    var tabs = document.querySelectorAll("#signModal .auth-tab");
    tabs.forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-tab") === tab);
    });
    var login = document.getElementById("loginForm");
    var reg = document.getElementById("registerForm");
    if (login) login.hidden = tab !== "login";
    if (reg) reg.hidden = tab !== "register";
    clearAuthError();
  }

  document.querySelectorAll("#signModal .auth-tab").forEach(function (btn) {
    btn.addEventListener("click", function () {
      setTab(btn.getAttribute("data-tab"));
    });
  });

  function fillProfile(user) {
    var map = {
      authName: (user && user.name) || "",
      pfName: (user && user.name) || "",
      pfEmail: (user && user.email) || "",
      pfPhone: (user && user.phone) || "",
      pfCity: (user && user.city) || "",
      pfAddress: (user && user.address) || "",
    };
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.value = map[id];
    });
  }

  function updateAuthUI(user) {
    var loggedOut = document.getElementById("authLoggedOut");
    var loggedIn = document.getElementById("authLoggedIn");
    var label = document.querySelector("#openSign .desktop-label");
    if (user) {
      if (loggedOut) loggedOut.hidden = true;
      if (loggedIn) loggedIn.hidden = false;
      fillProfile(user);
      if (label) label.textContent = (user.name || "Akaunti").split(" ")[0];
      var title = document.getElementById("authTitle");
      if (title) title.textContent = "Akaunti yako";
    } else {
      if (loggedOut) loggedOut.hidden = false;
      if (loggedIn) loggedIn.hidden = true;
      if (label) label.textContent = "Ingia";
      var t = document.getElementById("authTitle");
      if (t) t.textContent = "Karibu Bohari Katoliki";
    }
  }

  var loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAuthError();
      var btn = loginForm.querySelector("button");
      if (btn) btn.disabled = true;
      api("/api/auth/login/", {
        method: "POST",
        body: JSON.stringify({
          login: document.getElementById("loginId").value.trim(),
          password: document.getElementById("loginPassword").value,
        }),
      })
        .then(function (data) {
          setSession(data.token, data.user);
          updateAuthUI(data.user);
          if (window.updateCart) window.updateCart();
          if (window.closeModal) window.closeModal("signModal");
          if (window.showInfo)
            window.showInfo("Karibu tena", "Umeingia kwa mafanikio.");
          loginForm.reset();
        })
        .catch(function (err) {
          authError(err.message);
        })
        .finally(function () {
          if (btn) btn.disabled = false;
        });
    });
  }

  var registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAuthError();
      var btn = registerForm.querySelector("button");
      if (btn) btn.disabled = true;
      api("/api/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("regName").value.trim(),
          email: document.getElementById("regEmail").value.trim(),
          phone: document.getElementById("regPhone").value.trim(),
          password: document.getElementById("regPassword").value,
          password2: document.getElementById("regPassword2").value,
        }),
      })
        .then(function (data) {
          setSession(data.token, data.user);
          updateAuthUI(data.user);
          if (window.closeModal) window.closeModal("signModal");
          if (window.showInfo)
            window.showInfo(
              "Karibu Bohari Katoliki",
              "Akaunti yako imefunguliwa kwa mafanikio."
            );
          registerForm.reset();
        })
        .catch(function (err) {
          authError(err.message);
        })
        .finally(function () {
          if (btn) btn.disabled = false;
        });
    });
  }

  var profileForm = document.getElementById("profileForm");
  if (profileForm) {
    profileForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAuthError();
      var btn = profileForm.querySelector("button");
      if (btn) btn.disabled = true;
      api("/api/auth/profile/", {
        method: "PATCH",
        body: JSON.stringify({
          name: document.getElementById("pfName").value.trim(),
          email: document.getElementById("pfEmail").value.trim(),
          phone: document.getElementById("pfPhone").value.trim(),
          city: document.getElementById("pfCity").value.trim(),
          address: document.getElementById("pfAddress").value.trim(),
        }),
      })
        .then(function (user) {
          setSession(getToken(), user);
          updateAuthUI(user);
          authError("Taarifa zimehifadhiwa.", true);
        })
        .catch(function (err) {
          authError(err.message);
        })
        .finally(function () {
          if (btn) btn.disabled = false;
        });
    });
  }

  var passwordForm = document.getElementById("passwordForm");
  if (passwordForm) {
    passwordForm.addEventListener("submit", function (e) {
      e.preventDefault();
      clearAuthError();
      var btn = passwordForm.querySelector("button");
      if (btn) btn.disabled = true;
      api("/api/auth/change-password/", {
        method: "POST",
        body: JSON.stringify({
          old_password: document.getElementById("oldPw").value,
          new_password: document.getElementById("newPw").value,
          new_password2: document.getElementById("newPw2").value,
        }),
      })
        .then(function (data) {
          passwordForm.reset();
          authError(data.message || "Nenosiri limebadilishwa.", true);
        })
        .catch(function (err) {
          authError(err.message);
        })
        .finally(function () {
          if (btn) btn.disabled = false;
        });
    });
  }

  var logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", function () {
      api("/api/auth/logout/", { method: "POST" })
        .catch(function () {})
        .finally(function () {
          clearSession();
          updateAuthUI(null);
          if (window.closeModal) window.closeModal("signModal");
          if (window.showInfo) window.showInfo("Umetoka", "Umetoka kwenye akaunti yako.");
        });
    });
  }

  function loadOrders() {
    var box = document.getElementById("ordersList");
    if (!box) return;
    box.innerHTML = '<p class="hint">Inapakia oda...</p>';
    api("/api/orders/")
      .then(function (orders) {
        if (!orders || !orders.length) {
          box.innerHTML = '<p class="hint">Bado huna oda yoyote.</p>';
          return;
        }
        box.innerHTML = orders
          .map(function (o) {
            var items = (o.items || [])
              .map(function (it) {
                return (
                  '<li>' +
                  esc(it.product_name) +
                  " &times; " +
                  esc(it.quantity) +
                  " = " +
                  esc(moneyFmt(it.line_total)) +
                  "</li>"
                );
              })
              .join("");
            return (
              '<div class="auth-order"><div class="auth-order-top"><b>' +
              esc(o.number) +
              "</b><span>" +
              esc(o.status) +
              "</span></div>" +
              '<div class="hint">' +
              esc(o.created_at ? new Date(o.created_at).toLocaleDateString() : "") +
              " &bull; " +
              esc(moneyFmt(o.total)) +
              "</div><ul>" +
              items +
              "</ul></div>"
            );
          })
          .join("");
      })
      .catch(function (err) {
        box.innerHTML = '<p class="hint">' + esc(err.message) + "</p>";
      });
  }

  var ordersBox = document.getElementById("ordersBox");
  if (ordersBox) {
    ordersBox.addEventListener("toggle", function () {
      if (ordersBox.open) loadOrders();
    });
  }

  /* ------------------------------------------------------------------ */
  /* Checkout -> save order in MySQL, then open WhatsApp                 */
  /* ------------------------------------------------------------------ */
  var checkoutForm = document.getElementById("checkoutForm");
  if (checkoutForm) {
    checkoutForm.onsubmit = function (e) {
      e.preventDefault();
      var entries = Object.keys(cart)
        .filter(function (id) {
          return cart[id] > 0;
        })
        .map(function (id) {
          return { id: Number(id), qty: cart[id] };
        });
      if (!entries.length) {
        if (window.closeModal) window.closeModal("checkoutModal");
        if (window.showInfo)
          window.showInfo("Kikapu kiko wazi", "Tafadhali ongeza bidhaa kabla ya kuagiza.");
        return false;
      }
      var submitBtn = checkoutForm.querySelector("button");
      var payload = {
        customer_name: document.getElementById("customerName").value.trim(),
        phone: document.getElementById("customerPhone").value.trim(),
        city: document.getElementById("customerCity").value.trim(),
        address: document.getElementById("customerAddress").value.trim(),
        notes: document.getElementById("customerNotes").value.trim(),
        items: entries,
      };
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.dataset.label = submitBtn.textContent;
        submitBtn.textContent = "Inatuma oda...";
      }
      api("/api/orders/", { method: "POST", body: JSON.stringify(payload) })
        .then(function (data) {
          var order = data.order;
          var lines = (order.items || []).map(function (it) {
            return (
              "\u2022 " +
              it.product_name +
              " \u00d7 " +
              it.quantity +
              " = " +
              moneyFmt(it.line_total)
            );
          });
          var totals = [];
          if (Number(order.discount) > 0) {
            totals.push("*Jumla ndogo:* " + moneyFmt(order.subtotal));
            totals.push("*Punguzo:* -" + moneyFmt(order.discount));
            totals.push("*Jumla ya kulipa:* " + moneyFmt(order.total));
          } else {
            totals.push("*Jumla ya bidhaa:* " + moneyFmt(order.total));
          }
          var msg = [
            "*ODA MPYA - BOHARI KATOLIKI*",
            "Namba ya oda: " + order.number,
            "",
            "*Bidhaa zilizoagizwa:*",
          ]
            .concat(lines)
            .concat([
              "",
              "",
              "*Usafirishaji:* Gharama ithibitishwe na duka",
              "*Malipo:* Lipa mzigo ukifika",
              "",
              "*MAELEZO YA MTEJA*",
              "Jina: " + order.customer_name,
              "Simu: " + order.phone,
              "Mkoa/Mji: " + order.city,
              "Anwani: " + order.address,
              "Maelezo ya ziada: " + (order.notes || "Hakuna"),
              "",
              "Tafadhali thibitisha upatikanaji wa bidhaa, gharama ya usafirishaji na muda wa kufikisha mzigo.",
            ])
            .concat(totals)
            .join("\n");
          window.open(
            "https://wa.me/" + WA_NUMBER + "?text=" + encodeURIComponent(msg),
            "_blank",
            "noopener,noreferrer"
          );
          Object.keys(cart).forEach(function (k) {
            delete cart[k];
          });
          if (window.updateCart) window.updateCart();
          if (window.closeModal) window.closeModal("checkoutModal");
          if (window.showInfo)
            window.showInfo(
              "Oda imepokelewa",
              "Namba ya oda yako ni " +
                order.number +
                ". Oda imehifadhiwa. Tafadhali tuma ujumbe ndani ya WhatsApp ili ifike dukani."
            );
        })
        .catch(function (err) {
          if (window.showInfo)
            window.showInfo("Hitilafu ya oda", err.message);
        })
        .finally(function () {
          if (submitBtn) {
            submitBtn.disabled = false;
            if (submitBtn.dataset.label) submitBtn.textContent = submitBtn.dataset.label;
          }
        });
      return false;
    };
  }

  /* ------------------------------------------------------------------ */
  /* Newsletter                                                          */
  /* ------------------------------------------------------------------ */
  var newsletterForm = document.getElementById("newsletterForm");
  if (newsletterForm) {
    newsletterForm.onsubmit = function (e) {
      e.preventDefault();
      var input = newsletterForm.querySelector('input[type="email"]');
      var btn = newsletterForm.querySelector("button");
      if (!input) return false;
      if (btn) btn.disabled = true;
      api("/api/newsletter/", {
        method: "POST",
        body: JSON.stringify({ email: input.value.trim() }),
      })
        .then(function (data) {
          newsletterForm.reset();
          if (window.showInfo)
            window.showInfo("Asante!", data.message || "Tumepokea barua pepe yako.");
        })
        .catch(function (err) {
          if (window.showInfo) window.showInfo("Taarifa", err.message);
        })
        .finally(function () {
          if (btn) btn.disabled = false;
        });
      return false;
    };
  }

  /* ------------------------------------------------------------------ */
  /* Persistent cart                                                     */
  /* ------------------------------------------------------------------ */
  if (typeof products !== "undefined" && typeof cart !== "undefined") {
    var saveUpdateCart = window.updateCart || updateCart;
    window.updateCart = updateCart = function () {
      saveUpdateCart();
      try {
        localStorage.setItem(CART_KEY, JSON.stringify(cart));
      } catch (e) {}
    };
    try {
      var saved = JSON.parse(localStorage.getItem(CART_KEY) || "{}");
      Object.keys(saved).forEach(function (id) {
        var qty = saved[id];
        if (qty > 0 && products.some(function (p) { return String(p.id) === String(id); })) {
          cart[id] = qty;
        }
      });
    } catch (e) {}
    updateCart();
  }

  /* ------------------------------------------------------------------ */
  /* Restore logged-in session                                           */
  /* ------------------------------------------------------------------ */
  var storedUser = getStoredUser();
  updateAuthUI(storedUser);
  if (getToken()) {
    api("/api/auth/profile/")
      .then(function (user) {
        setSession(getToken(), user);
        updateAuthUI(user);
      })
      .catch(function () {
        clearSession();
        updateAuthUI(null);
      });
  }
})();


/* Language toggle: Swahili / English */
(function () {
  var LANG_KEY = "bk_lang";
  var saved = localStorage.getItem(LANG_KEY);
  var current = saved === "en" ? "en" : "sw";

  var strings = {
    sw: {
      sign: "Ingia", cart: "Kikapu", search: "Tafuta hapa", searchBtn: "Tafuta",
      all: "Vyote", available: "Zilizopo", seasonal: "Msimu huu",
      categories: {
        "All": "Vyote", "Zilizopo": "Zilizopo", "Msimu": "Msimu huu",
        "Ekaristi": "Ekaristi", "Rozali": "Rozali", "Biblia": "Biblia",
        "Majalada ya Biblia": "Majalada ya Biblia", "Divai ya misa": "Divai",
        "Mavazi ya liturujia": "Mavazi ya mapadre", "Mashati ya mapadre": "Mashati yetu",
        "Misalaba": "Misalaba", "Mishumaa": "Mishumaa", "Sanamu": "Sanamu",
        "Vifaa vya liturujia": "Vifaa vya liturujia"
      }
    },
    en: {
      sign: "Sign in", cart: "Cart", search: "Search here", searchBtn: "Search",
      all: "All", available: "Available", seasonal: "Seasonal",
      categories: {
        "All": "All", "Zilizopo": "Available", "Msimu": "Seasonal",
        "Ekaristi": "Eucharist", "Rozali": "Rosary", "Biblia": "Bible",
        "Majalada ya Biblia": "Bible volumes", "Divai ya misa": "Mass wine",
        "Mavazi ya liturujia": "Liturgical vestments", "Mashati ya mapadre": "Priest shirts",
        "Misalaba": "Crucifixes", "Mishumaa": "Candles", "Sanamu": "Statues",
        "Vifaa vya liturujia": "Liturgical items"
      }
    }
  };

  function apply() {
    var t = strings[current];
    document.documentElement.lang = current === "en" ? "en" : "sw";
    var sign = document.getElementById("signLabel");
    if (sign) sign.textContent = t.sign;
    var cart = document.getElementById("cartLabel");
    if (cart) cart.textContent = t.cart;
    var search = document.getElementById("searchInput");
    if (search) search.placeholder = t.search;
    var searchBtn = document.getElementById("searchBtn");
    if (searchBtn) searchBtn.textContent = t.searchBtn;
    document.querySelectorAll(".categories .pill").forEach(function (btn) {
      var key = btn.getAttribute("data-category");
      if (t.categories[key]) btn.textContent = t.categories[key];
    });
    document.querySelectorAll("#langSwitch button").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === current);
    });
    localStorage.setItem(LANG_KEY, current);
    document.dispatchEvent(new CustomEvent("bk:languagechange", { detail: { lang: current } }));
  }

  document.addEventListener("DOMContentLoaded", function () {
    var wrap = document.getElementById("langSwitch");
    if (!wrap) return;
    wrap.addEventListener("click", function (e) {
      var btn = e.target.closest("button[data-lang]");
      if (!btn) return;
      current = btn.getAttribute("data-lang") === "en" ? "en" : "sw";
      apply();
    });
    apply();
  });
})();
/* Admin footer password gate */
(function () {
  function getCookie(name) {
    var m = document.cookie.match(new RegExp("(?:^|; )" + name.replace(/([.*+?^${}()|[\]\\])/g, "\\$1") + "=([^;]*)"));
    return m ? decodeURIComponent(m[1]) : "";
  }

  function buildGate() {
    var overlay = document.createElement("div");
    overlay.className = "bk-gate-overlay";
    overlay.id = "bkAdminGate";
    overlay.innerHTML =
      '<div class="bk-gate-card" role="dialog" aria-modal="true" aria-labelledby="bkGateTitle">' +
      '<h3 id="bkGateTitle">Ufikiaji wa Admin</h3>' +
      '<p>Weka nenosiri la msimamizi ili kuingia dashibodi.</p>' +
      '<div class="bk-gate-err" id="bkGateErr"></div>' +
      '<form id="bkGateForm" autocomplete="off">' +
      '<label for="bkGatePw">Nenosiri</label>' +
      '<input id="bkGatePw" name="password" type="password" autocomplete="current-password" required>' +
      '<div class="bk-gate-actions">' +
      '<button type="submit">Ingia</button>' +
      '<button type="button" class="bk-gate-cancel" id="bkGateCancel">Ghairi</button>' +
      "</div></form></div>";
    document.body.appendChild(overlay);
    return overlay;
  }

  document.addEventListener("DOMContentLoaded", function () {
    var link = document.getElementById("adminGate");
    if (!link) return;
    var overlay = buildGate();
    var form = overlay.querySelector("#bkGateForm");
    var input = overlay.querySelector("#bkGatePw");
    var err = overlay.querySelector("#bkGateErr");
    var submitBtn = form.querySelector('button[type=submit]');

    function open(e) {
      if (e) e.preventDefault();
      err.className = "bk-gate-err";
      err.textContent = "";
      input.value = "";
      overlay.classList.add("open");
      setTimeout(function () { input.focus(); }, 30);
    }
    function close() {
      overlay.classList.remove("open");
    }

    link.addEventListener("click", open);
    overlay.querySelector("#bkGateCancel").addEventListener("click", close);
    overlay.addEventListener("click", function (e) { if (e.target === overlay) close(); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && overlay.classList.contains("open")) close();
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var password = input.value;
      if (!password) { showErr("Weka nenosiri."); return; }
      submitBtn.disabled = true;
      var body = new URLSearchParams();
      body.set("password", password);
      fetch("/dashboard/unlock/", {
        method: "POST",
        headers: { "X-CSRFToken": getCookie("csrftoken"), "Content-Type": "application/x-www-form-urlencoded" },
        credentials: "same-origin",
        body: body.toString(),
      })
        .then(function (res) { return res.json().then(function (d) { return { ok: res.ok, data: d }; }); })
        .then(function (r) {
          if (r.ok && r.data && r.data.ok) {
            window.location.href = r.data.redirect || "/dashboard/";
          } else {
            showErr((r.data && r.data.error) || "Nenosiri si sahihi.");
            submitBtn.disabled = false;
            input.select();
          }
        })
        .catch(function () {
          showErr("Hitilafu imetokea. Jaribu tena.");
          submitBtn.disabled = false;
        });
    });

    function showErr(msg) {
      err.textContent = msg;
      err.className = "bk-gate-err show";
    }
  });
})();
