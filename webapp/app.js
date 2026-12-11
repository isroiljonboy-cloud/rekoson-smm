// Rekoson — DistroHub yordamchisi: Mini App — bot bilan bir xil /api endpointlarni chaqiradi.
// Telegram ichida ochilganda Telegram.WebApp ishlaydi, brauzerda ochilganda
// oddiy veb-sahifa sifatida ham ishlaydi (demo rejimi).

(function () {
  var tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) { tg.ready(); tg.expand(); }

  var PROFILE_KEY = "rekoson_profile";
  var DEMO_PROFILE = {
    name: "Jasur — savdo agenti",
    niche: "agent",
    address: "Andijon viloyati, Shahrixon tumani",
    phone: "+99890 123 45 67",
    product: "oziq-ovqat mahsulotlari"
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
    document.getElementById("p-niche").value = p.role || p.niche || "dealer";
    document.getElementById("p-address").value = p.address || "";
    document.getElementById("p-phone").value = p.phone || "";
    document.getElementById("p-product").value = p.product || "";
  }

  function readProfileForm() {
    var role = document.getElementById("p-niche").value;
    var region = document.getElementById("p-address").value.trim();
    return {
      name: document.getElementById("p-name").value.trim(),
      role: role,
      niche: role,
      region: region,
      address: region,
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
    if (!p.name) { alert("Ism yoki kompaniya nomini yozing"); return; }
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
      var scoreHtml = "";
      if (data.post.score) {
        scoreHtml = "\n\n📊 <b>Viral ball: " + data.post.score.score + "/100</b>" +
          (data.post.score.tips && data.post.score.tips.length ?
            "\n" + data.post.score.tips.map(function (t) { return "• " + esc(t); }).join("\n") : "");
      }
      show(box, "<h4>" + esc(data.post.topic) + " — " + esc(data.post.format) + "</h4>" +
        esc(data.post.text) + "\n\n<span class=\"sells\">🎯 Bu post nimani sotadi? " +
        esc(data.post.sells) + "</span>" + scoreHtml);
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

  // Sinov Reels
  document.getElementById("gen-trial").addEventListener("click", async function () {
    var topic = document.getElementById("trial-topic").value.trim();
    var box = document.getElementById("trial-result");
    if (!topic) { alert("Reels mavzusini yozing"); return; }
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/trial", { profile: getProfile(), topic: topic });
      var t = data.trial;
      var html = "<h4>🎬 Sinov Reels — " + esc(t.topic) + "</h4><b>3 ta hook:</b>\n";
      t.hooks.forEach(function (h, i) {
        html += (i + 1) + ". \"" + esc(h.text) + "\" — 📊 " + h.score + "/100 (" + esc(h.reason) + ")\n";
      });
      html += "\n<b>📹 Ssenariy (15–30 s):</b>\n";
      t.scenario.forEach(function (s) {
        html += "<b>" + esc(s.time) + "</b> — " + esc(s.shot) + "\nEkranda: " + esc(s.onscreen) +
          "\nOvoz: \"" + esc(s.voiceover) + "\"\n";
      });
      html += "\n<b>✍️ Caption:</b>\n" + esc(t.caption);
      html += "\n\n<b>✅ Sinov checklisti:</b>\n" + t.checklist.map(function (c, i) { return (i + 1) + ". " + esc(c); }).join("\n");
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });
  document.getElementById("gen-verdict").addEventListener("click", async function () {
    var views = parseInt(document.getElementById("trial-views").value, 10);
    var likes = parseInt(document.getElementById("trial-likes").value, 10);
    var box = document.getElementById("verdict-result");
    if (isNaN(views) || isNaN(likes)) { alert("Ko'rishlar va like'lar sonini kiriting"); return; }
    box.hidden = false; box.textContent = "Hisoblanmoqda...";
    try {
      var data = await api("/api/trial-verdict", { views: views, likes: likes });
      show(box, "<h4>" + esc(data.verdict.title) + "</h4>" + esc(data.verdict.text));
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });

  // Hafta rejasi — tasdiqlash (tasdiqlar shu qurilmada saqlanadi)
  function weekKey() {
    var d = new Date();
    var day = d.getDay() === 0 ? 7 : d.getDay();
    d.setDate(d.getDate() - (day - 1));
    return d.toISOString().slice(0, 10);
  }
  function getApproved() {
    try { return JSON.parse(localStorage.getItem("rekoson_approved_" + weekKey()) || "[]"); }
    catch (e) { return []; }
  }
  function getOverrides() {
    try { return JSON.parse(localStorage.getItem("rekoson_overrides_" + weekKey()) || "{}"); }
    catch (e) { return {}; }
  }
  function saveApproved(list) {
    try { localStorage.setItem("rekoson_approved_" + weekKey(), JSON.stringify(list)); } catch (e) {}
  }
  function saveOverrides(obj) {
    try { localStorage.setItem("rekoson_overrides_" + weekKey(), JSON.stringify(obj)); } catch (e) {}
  }
  function renderWeek(plan) {
    var approved = getApproved();
    var overrides = getOverrides();
    var html = "<h4>Hafta rejasi — " + esc(plan.business) + " (" + approved.length + "/5 tasdiqlangan)</h4>";
    plan.days.forEach(function (d, i) {
      var mark = approved.indexOf(i) >= 0 ? "✅" : "⏳";
      var topic = overrides[i] || d.topic;
      var score = d.score ? "📊 " + d.score.score + "/100" : "";
      html += "<div class=\"day\"><b>" + mark + " " + esc(d.day) + "</b> — " + esc(d.format) +
        "<br>" + esc(topic) + "<br><span class=\"sells\">🎯 " + esc(d.sells) + " " + score + "</span>" +
        "<br><button class=\"secondary\" data-approve=\"" + i + "\">✅ Tasdiqlash</button> " +
        "<button class=\"secondary\" data-edit=\"" + i + "\">✏️ O'zgartirish</button></div>";
    });
    return html;
  }
  var lastWeekPlan = null;
  document.getElementById("gen-week").addEventListener("click", async function () {
    var box = document.getElementById("week-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/plan", { profile: getProfile() });
      lastWeekPlan = data.plan;
      show(box, renderWeek(data.plan));
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });
  document.getElementById("week-result").addEventListener("click", function (e) {
    var btn = e.target.closest("button[data-approve], button[data-edit]");
    if (!btn || !lastWeekPlan) return;
    var box = document.getElementById("week-result");
    if (btn.dataset.approve !== undefined) {
      var approved = getApproved();
      var idx = parseInt(btn.dataset.approve, 10);
      if (approved.indexOf(idx) < 0) { approved.push(idx); saveApproved(approved); }
      show(box, renderWeek(lastWeekPlan));
    } else {
      var i = parseInt(btn.dataset.edit, 10);
      var current = (getOverrides()[i] || lastWeekPlan.days[i].topic);
      var next = prompt("Yangi matnni yozing:", current);
      if (next === null) return;
      var overrides = getOverrides();
      overrides[i] = next.trim();
      saveOverrides(overrides);
      show(box, renderWeek(lastWeekPlan));
    }
  });

  // Hooklar + maslahatlar
  document.getElementById("gen-hooks").addEventListener("click", async function () {
    var box = document.getElementById("hooks-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var profile = getProfile();
      var data = await api("/api/hooks?role=" + encodeURIComponent(profile.role || profile.niche || "dealer"));
      var html = data.hooks.map(function (h, i) { return (i + 1) + ". \"" + esc(h) + "\""; }).join("\n");
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
  });
  document.querySelectorAll("button[data-tips]").forEach(function (btn) {
   btn.addEventListener("click", async function () {
    var box = document.getElementById("tips-result");
    box.hidden = false; box.textContent = "Tayyorlanmoqda...";
    try {
      var data = await api("/api/tips?section=" + encodeURIComponent(btn.dataset.tips));
      var html = data.tips.map(function (t) { return "<b>" + esc(t.title) + "</b>\n" + esc(t.text); }).join("\n\n");
      show(box, html);
    } catch (e) { box.textContent = "Xatolik: " + e.message; }
   });
  });

  // Muso
  function askMuso(q) {
    var box = document.getElementById("mosi-result");
    box.hidden = false; box.textContent = "Muso o'ylamoqda...";
    api("/api/muso", { profile: getProfile(), question: q })
      .then(function (data) { show(box, "<h4>💬 Muso:</h4>" + esc(data.answer)); })
      .catch(function (e) { box.textContent = "Xatolik: " + e.message; });
  }
  document.getElementById("ask-mosi").addEventListener("click", function () {
    var q = document.getElementById("mosi-q").value.trim();
    if (!q) { alert("Savolingizni yozing"); return; }
    askMuso(q);
  });
  document.querySelectorAll(".chips button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.getElementById("mosi-q").value = b.dataset.q;
      askMuso(b.dataset.q);
    });
  });
})();
