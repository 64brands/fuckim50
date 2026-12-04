/* The I'M 50! Show — site behaviour (menu, filters, search, video facade, transcript search, forms). */
(function () {
  "use strict";
  var doc = document;
  var root = doc.documentElement;

  /* Mobile menu */
  var menuBtn = doc.querySelector(".menu-btn");
  var drawer = doc.getElementById("drawer");
  function setMenu(open) {
    if (!menuBtn || !drawer) return;
    doc.body.classList.toggle("menu-open", open);
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (open) drawer.removeAttribute("inert"); else drawer.setAttribute("inert", "");
  }
  if (menuBtn && drawer) {
    setMenu(false);
    menuBtn.addEventListener("click", function () {
      setMenu(!doc.body.classList.contains("menu-open"));
    });
    drawer.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    doc.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && doc.body.classList.contains("menu-open")) { setMenu(false); menuBtn.focus(); }
    });
    window.matchMedia("(min-width: 768px)").addEventListener("change", function (m) { if (m.matches) setMenu(false); });
  }

  /* Episode filters + search */
  doc.querySelectorAll("[data-episode-list]").forEach(function (wrap) {
    var cards = Array.prototype.slice.call(wrap.querySelectorAll("[data-cats]"));
    var pills = Array.prototype.slice.call(wrap.querySelectorAll(".filter"));
    var search = wrap.querySelector("input[type=search]");
    var empty = wrap.querySelector(".empty-note");
    var current = "all";
    function apply() {
      var q = search ? search.value.trim().toLowerCase() : "";
      var shown = 0;
      cards.forEach(function (card) {
        var okCat = current === "all" || (" " + card.getAttribute("data-cats") + " ").indexOf(" " + current + " ") !== -1;
        var okText = !q || (card.getAttribute("data-search") || card.textContent).toLowerCase().indexOf(q) !== -1;
        var show = okCat && okText;
        card.hidden = !show;
        if (show) shown++;
      });
      if (empty) {
        empty.hidden = shown !== 0;
        var msg = empty.querySelector("[data-msg]");
        if (msg) msg.textContent = current === "video" && !q
          ? "Video episodes are landing on YouTube soon. Subscribe so you don't miss the first one."
          : "No episodes match that yet. Try another search or filter.";
      }
    }
    pills.forEach(function (pill) {
      pill.addEventListener("click", function () {
        current = pill.getAttribute("data-filter");
        pills.forEach(function (p) { p.setAttribute("aria-pressed", p === pill ? "true" : "false"); });
        apply();
      });
    });
    if (search) search.addEventListener("input", apply);
  });

  /* YouTube facade: load the real player only when tapped */
  doc.querySelectorAll(".yt-facade").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var id = btn.getAttribute("data-id");
      var start = btn.getAttribute("data-start") || "0";
      var iframe = doc.createElement("iframe");
      iframe.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + "?autoplay=1&rel=0&playsinline=1&start=" + start;
      iframe.title = btn.getAttribute("aria-label") || "YouTube video";
      iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      iframe.allowFullscreen = true;
      btn.replaceWith(iframe);
    });
  });

  /* Chapters: jump the video (if loaded) or open YouTube at the time */
  doc.querySelectorAll("[data-seek]").forEach(function (el) {
    el.addEventListener("click", function (e) {
      var facade = doc.querySelector(".yt-facade");
      if (facade) {
        e.preventDefault();
        facade.setAttribute("data-start", el.getAttribute("data-seek"));
        facade.click();
        facade = null;
        doc.querySelector(".video-wrap").scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  });

  /* Transcript search with highlighting */
  doc.querySelectorAll(".transcript").forEach(function (box) {
    var input = box.querySelector("input[type=search]");
    var body = box.querySelector(".transcript-body");
    var count = box.querySelector(".count");
    var nextBtn = box.querySelector("[data-next]");
    if (!input || !body) return;
    var original = body.innerHTML;
    var marks = [];
    var idx = -1;
    function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    function highlight(node, re) {
      if (node.nodeType === 3) {
        var text = node.nodeValue;
        if (!re.test(text)) return;
        re.lastIndex = 0;
        var frag = doc.createDocumentFragment();
        var last = 0, m;
        while ((m = re.exec(text))) {
          frag.appendChild(doc.createTextNode(text.slice(last, m.index)));
          var mark = doc.createElement("mark");
          mark.textContent = m[0];
          frag.appendChild(mark);
          last = m.index + m[0].length;
        }
        frag.appendChild(doc.createTextNode(text.slice(last)));
        node.parentNode.replaceChild(frag, node);
      } else if (node.nodeType === 1 && node.tagName !== "MARK") {
        Array.prototype.slice.call(node.childNodes).forEach(function (c) { highlight(c, re); });
      }
    }
    function go(i) {
      if (!marks.length) return;
      if (idx >= 0) marks[idx].classList.remove("current");
      idx = (i + marks.length) % marks.length;
      marks[idx].classList.add("current");
      var top = marks[idx].offsetTop - body.offsetTop - 60;
      body.scrollTo({ top: top, behavior: "smooth" });
      if (count) count.textContent = (idx + 1) + " of " + marks.length;
    }
    var timer;
    input.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        body.innerHTML = original;
        marks = []; idx = -1;
        var q = input.value.trim();
        if (q.length < 2) { if (count) count.textContent = ""; if (nextBtn) nextBtn.hidden = true; return; }
        highlight(body, new RegExp(escapeRe(q), "gi"));
        marks = Array.prototype.slice.call(body.querySelectorAll("mark"));
        if (nextBtn) nextBtn.hidden = marks.length < 2;
        if (!marks.length) { if (count) count.textContent = "No matches"; return; }
        go(0);
      }, 200);
    });
    input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); go(idx + 1); } });
    if (nextBtn) nextBtn.addEventListener("click", function () { go(idx + 1); });
  });

  /* reCAPTCHA v3: loaded on first use of a form, only when a site key is set */
  var rcMeta = doc.querySelector('meta[name="recaptcha-site-key"]');
  var rcKey = rcMeta ? rcMeta.getAttribute("content") : "";
  var rcLoading = null;
  function loadRecaptcha() {
    if (!rcKey) return Promise.resolve(null);
    if (rcLoading) return rcLoading;
    rcLoading = new Promise(function (resolve) {
      var s = doc.createElement("script");
      s.src = "https://www.google.com/recaptcha/api.js?render=" + encodeURIComponent(rcKey);
      s.async = true;
      s.onload = function () { window.grecaptcha.ready(function () { resolve(window.grecaptcha); }); };
      s.onerror = function () { resolve(null); };
      doc.head.appendChild(s);
    });
    return rcLoading;
  }
  function recaptchaToken(action) {
    return loadRecaptcha().then(function (g) {
      if (!g) return "";
      return g.execute(rcKey, { action: action }).then(null, function () { return ""; });
    });
  }

  /* Forms posting JSON to the Worker */
  doc.querySelectorAll("form[data-endpoint]").forEach(function (form) {
    var status = form.querySelector(".form-status");
    var button = form.querySelector("button[type=submit]");
    var buttonText = button ? button.textContent : "";
    var endpoint = form.getAttribute("data-endpoint");
    var action = endpoint.indexOf("guest") !== -1 ? "guest" : endpoint.indexOf("subscribe") !== -1 ? "subscribe" : "contact";
    form.addEventListener("focusin", function () { loadRecaptcha(); }, { once: true });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var data = {};
      new FormData(form).forEach(function (v, k) { data[k] = String(v); });
      if (button) { button.disabled = true; button.textContent = "Sending…"; }
      if (status) { status.className = "form-status"; status.textContent = ""; }
      recaptchaToken(action)
        .then(function (token) {
          if (token) data.recaptcha_token = token;
          return fetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
          });
        })
        .then(function (r) { return r.json().catch(function () { return { ok: false }; }); })
        .then(function (res) {
          if (res && res.ok) {
            form.reset();
            if (status) { status.className = "form-status ok"; status.textContent = form.getAttribute("data-success") || "Thanks!"; }
          } else {
            throw new Error((res && res.error) || "failed");
          }
        })
        .catch(function () {
          if (status) { status.className = "form-status err"; status.textContent = "Sorry, that didn't go through. Please try again in a moment."; }
        })
        .then(function () { if (button) { button.disabled = false; button.textContent = buttonText; } });
    });
  });

  /* Contact form: preselect the enquiry type from ?type=media|partnerships|guest */
  var typeSelect = doc.getElementById("c-subject");
  if (typeSelect) {
    var t = (new URLSearchParams(location.search).get("type") || "").toLowerCase();
    var map = { media: "Media Enquiries", partnerships: "Commercial Partnerships", guest: "Become a Guest" };
    if (map[t]) typeSelect.value = map[t];
  }

  /* Copy RSS feed */
  doc.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var input = doc.querySelector(btn.getAttribute("data-copy"));
      var note = doc.querySelector(".rss-note");
      if (!input) return;
      function done(ok) {
        if (note) note.textContent = ok ? "Copied. Paste it into your podcast app’s ‘Add by URL’ option." : "Press and hold the address to copy it.";
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(input.value).then(function () { done(true); }, function () { input.select(); done(false); });
      } else { input.select(); done(document.execCommand && document.execCommand("copy")); }
    });
  });

  root.classList.add("js");
})();
