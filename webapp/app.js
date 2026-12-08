// Rekoson SMM Mini App — bot bilan bir xil /api endpointlarni chaqiradi.
// Telegram ichida ochilganda Telegram.WebApp ishlaydi, brauzerda ochilganda
// oddiy veb-sahifa sifatida ham ishlaydi (demo rejimi).

(function () {
  var tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) { tg.ready(); tg.expand(); }

  var PROFILE_KEY = "rekoson_profile";
  var DEMO_PROFILE = {
    name: "Nodir Market",
    niche: "grocery",
    address: "Shahrixon, maktab ro'parasida",
    phone: "+99893 577 32 72",
    product: "yangi sabzavotlar, bolalar va ayollar kiyimlari"
  };

  function getProfile() {
    try {
      var raw = localStorage.getItem(PROFILE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (e) { return {}; }
  }

  function setProfile(p) {
    try { localStorage.setItem(PROFILE_KEY, JSON.stringify(p)); } catch (e) {}
  }

  function fillProfileForm(p) {
    document.getElementById("p-name").value = p.name || "";
    document.getElementById("p-niche").value = p.niche || "grocery";
    document.getElementById("p-address").value = p.address || "";
    document.getElementById("p-phone").value = p.phone || "";
    document.getElementById("p-product").value = p.product || "";
  }

  function readProfileForm() {
    return {
      name: document.getElementById("p-name").value.trim(),
      niche: document.getElementById("p-niche").value,
      address: document.getElementById("p-address").value.trim(),
      phone: document.getElementById("p-phone").value.trim(),
      product: document.getElementById("p-product").value.trim()
    };
  }

  function show(el, html) { el.hidden = false; el.innerHTML = html; }
  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  async function api(path, body) {
    var res = await fetch(path, {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined
    });
    var data = await res.json();
    if (!data.ok) throw new Error(data.error || "Xatolik yuz berdi");
    return data;
  }

  // Tablar
  document.getElementById("tabs").addEventListener("click", function (e) {
    var btn = e.target.closest("button[data-tab]");
    if (!btn) return;
    document.querySelectorAll("#tabs button").forEach(function (b) { b.classList.remove("active"); });
    btn.classList.add("active");
    document.querySelectorAll(".tab").forEach(function (s) { s.classList.remove("active"); });
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  });

  // Profil
  fillProfileForm(getProfile());
  document.getElementById("save-profile").addEventListener("click", function () {
    var p = readProfileForm();
    if (!p.name) { alert("Biznes nomini yozing"); return; }
    setProfile(p);
    document.getElementById("profile-saved").hidden = false;
  });
  document.getElementById("fill-demo").addEventListener("click", function () {
    fillProfileForm(DEMO_PROFILE);
    setProfile(DEMO_PROFILE);
    document.getElementById("profile-saved").hidden = false;
  });

  // Post generatori
  var lastPostText = "";
  document.getElementById("gen-post").addEventListener("click", async function () {
    var topic = document.getElementById("post-topic").value;
    var format = document.getElementById("post-format").value;
    var box = document.getElementById("post-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/post", { profile: getProfile(), topic: topic, format: format });
      lastPostText = data.post.text;
      show(box, "<h4>" + esc(data.post.topic) + " — " + esc(data.post.format) + "</h4>" +
        esc(data.post.text) + "\n\n<span class=\"sells\">🎯 Bu post nimani sotadi? " +
        esc(data.post.sells) + "</span>");
      document.getElementById("copy-post").hidden = false;
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });
  document.getElementById("copy-post").addEventListener("click", function () {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(lastPostText).then(function () { alert("Nusxalandi ✅"); });
    }
  });

  // Kontent reja
  document.getElementById("gen-plan").addEventListener("click", async function () {
    var box = document.getElementById("plan-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/plan", { profile: getProfile() });
      var html = "<h4>1 haftalik reja — " + esc(data.plan.business) + "</h4>";
      data.plan.days.forEach(function (d) {
        html += "<div class=\"day\"><b>" + esc(d.day) + "</b> — " + esc(d.format) +
          "<br>" + esc(d.topic) +
          "<br><span class=\"sells\">🎯 " + esc(d.sells) + "</span></div>";
      });
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });

  // Hooklar + maslahatlar
  document.getElementById("gen-hooks").addEventListener("click", async function () {
    var box = document.getElementById("hooks-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var profile = getProfile();
      var data = await api("/api/hooks?niche=" + encodeURIComponent(profile.niche || "grocery"));
      var html = data.hooks.map(function (h, i) { return (i + 1) + ". \"" + esc(h) + "\""; }).join("\n");
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });
  document.getElementById("gen-tips").addEventListener("click", async function () {
    var box = document.getElementById("tips-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/tips");
      var html = data.tips.map(function (t) { return "<b>" + esc(t.title) + "</b>\n" + esc(t.text); }).join("\n\n");
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });

  // Mosi
  function askMosi(q) {
    var box = document.getElementById("mosi-result");
    box.hidden = false; box.textContent = "Mosi o'ylamoqda...";
    api("/api/mosi", { profile: getProfile(), question: q })
      .then(function (data) { show(box, "<h4>🤖 Mosi:</h4>" + esc(data.answer)); })
      .catch(function (e) { box.textContent = "Xatolik: " + e.message; });
  }
  document.getElementById("ask-mosi").addEventListener("click", function () {
    var q = document.getElementById("mosi-q").value.trim();
    if (!q) { alert("Savolingizni yozing"); return; }
    askMosi(q);
  });
  document.querySelectorAll(".chips button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.getElementById("mosi-q").value = b.dataset.q;
      askMosi(b.dataset.q);
    });
  });
})();
