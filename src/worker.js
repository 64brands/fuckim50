/**
 * Production Worker (fuckim50) for im50show.com.
 * Runs first on every request so the other domains can redirect to im50show.com.
 * Static pages are then served from the assets pipeline. /api/contact sends mail via Resend.
 */

var ALLOWED_SUBJECTS = [
  "Become a Guest",
  "General Comments",
  "Media Enquiries",
  "Commercial Partnerships",
  "Commercial Opportunities",
  "General Enquiry",
];

var CONTACT_TO = "paul@64.com.au";
// All enquiries go to Paul's master inbox. Sent from the shared 64 Brands Resend domain.
var CONTACT_FROM = "\"The I'M 50! Show\" <noreply@send.64.com.au>";

function isContactApi(pathname) {
  return pathname === "/api/contact" || pathname === "/api/contact/";
}

function isRetiredThingsPath(pathname) {
  return (
    pathname === "/things-im-doing" ||
    pathname === "/things-im-doing/" ||
    pathname.indexOf("/things-im-doing/") === 0
  );
}

// im50show.com is the main address. The old show domains (and any www.)
// are still attached to this Worker and 301-redirect here, keeping the path.
var CANONICAL_HOST = "im50show.com";
var REDIRECT_HOSTS = [
  "www.im50show.com",
  "theim50show.com",
  "www.theim50show.com",
  "fi50.show",
  "www.fi50.show",
  "fuckim50.show",
  "www.fuckim50.show",
];

function shouldRedirectHost(hostname) {
  return REDIRECT_HOSTS.indexOf(String(hostname || "").toLowerCase()) !== -1;
}

function canonicalUrl(url, pathname) {
  var target = new URL(url.toString());
  target.protocol = "https:";
  target.hostname = CANONICAL_HOST;
  target.port = "";
  if (pathname) {
    target.pathname = pathname;
    target.search = "";
  }
  return target.toString();
}

// Browsers keep this redirect for an hour only, so a future address change can't get stuck.
function redirect(location) {
  return new Response(null, {
    status: 301,
    headers: { Location: location, "Cache-Control": "public, max-age=3600" },
  });
}

function json(body, status, extraHeaders) {
  return new Response(JSON.stringify(body), {
    status: status,
    headers: Object.assign(
      { "Content-Type": "application/json" },
      extraHeaders || {}
    ),
  });
}

function wordCount(text) {
  var trimmed = String(text || "").trim();
  if (!trimmed) return 0;
  return trimmed.split(/\s+/).filter(Boolean).length;
}

function isEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value || "").trim());
}

function headerSafe(value) {
  return String(value || "")
    .replace(/[\0\r\n]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function validateContact(body) {
  if (!body || typeof body !== "object") {
    return "invalid-request";
  }
  if (String(body.website || "").trim() !== "") {
    return "ignored";
  }
  if (ALLOWED_SUBJECTS.indexOf(String(body.subject || "").trim()) === -1) {
    return "invalid-subject";
  }
  if (!String(body.name || "").trim()) {
    return "invalid-name";
  }
  if (!isEmail(body.email)) {
    return "invalid-email";
  }
  var message = String(body.message || "");
  if (!message.trim()) {
    return "invalid-message";
  }
  if (wordCount(message) > 500) {
    return "message-too-long";
  }
  return null;
}

function formatSubmittedAest(date) {
  var parts = new Intl.DateTimeFormat("en-AU", {
    timeZone: "Australia/Sydney",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    timeZoneName: "short",
  }).formatToParts(date);
  var get = function (type) {
    var found = parts.filter(function (part) {
      return part.type === type;
    })[0];
    return found ? found.value : "";
  };
  var month = get("month").replace("Sept", "Sep");
  var period = get("dayPeriod").toLowerCase();
  return (
    get("day") +
    " " +
    month +
    " " +
    get("year") +
    ", " +
    get("hour") +
    ":" +
    get("minute") +
    " " +
    period +
    " " +
    get("timeZoneName")
  );
}

function buildEmail(body) {
  var submitted = formatSubmittedAest(new Date());
  var subject = headerSafe(body.subject);
  var name = headerSafe(body.name);
  var email = headerSafe(body.email);
  var phone = headerSafe(body.phone);
  var message = String(body.message).trim();
  var safeEmail = escapeHtml(email);

  var text = [
    "New I'M 50! Show website enquiry",
    "",
    "Enquiry Type: " + subject,
    "Name: " + name,
    "Email: " + email,
    "Phone: " + (phone || "—"),
    "",
    "Message:",
    message,
    "",
    "Submitted: " + submitted,
  ].join("\n");

  var html =
    '<!DOCTYPE html><html><body style="margin:0;padding:0;background:#f4f5f5;">' +
    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f5f5;">' +
    '<tr><td align="center" style="padding:32px 16px;">' +
    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:740px;background:#ffffff;border-radius:16px;">' +
    '<tr><td style="padding:40px 40px 36px;font-family:system-ui,-apple-system,BlinkMacSystemFont,sans-serif;font-size:16px;line-height:1.5;color:#1a1a1a;">' +
    '<h1 style="margin:0 0 28px;font-size:26px;line-height:1.25;font-weight:700;color:#1a1a1a;">New I&#39;M 50! Show website enquiry</h1>' +
    '<p style="margin:0 0 16px;"><strong>Enquiry Type:</strong> ' +
    escapeHtml(subject) +
    "</p>" +
    '<p style="margin:0 0 16px;"><strong>Name:</strong> ' +
    escapeHtml(name) +
    "</p>" +
    '<p style="margin:0 0 16px;"><strong>Email:</strong> <a href="mailto:' +
    encodeURIComponent(email).replace(/%40/g, "@") +
    '" style="color:#017efe;text-decoration:underline;">' +
    safeEmail +
    "</a></p>" +
    '<p style="margin:0 0 16px;"><strong>Phone:</strong> ' +
    escapeHtml(phone || "—") +
    "</p>" +
    '<p style="margin:0 0 8px;"><strong>Message:</strong></p>' +
    '<p style="margin:0 0 16px;">' +
    escapeHtml(message).replace(/\n/g, "<br>") +
    "</p>" +
    '<p style="margin:0;"><strong>Submitted:</strong> ' +
    escapeHtml(submitted) +
    "</p>" +
    "</td></tr></table></td></tr></table></body></html>";

  return {
    from: CONTACT_FROM,
    to: [CONTACT_TO],
    reply_to: email,
    subject: "I'M 50! Show Contact — " + subject + " — " + name,
    text: text,
    html: html,
  };
}

async function handleContact(request, env) {
  if (request.method !== "POST") {
    return json(
      { ok: false, error: "method-not-allowed" },
      405,
      { Allow: "POST" }
    );
  }

  var body;
  try {
    body = await request.json();
  } catch (err) {
    return json({ ok: false, error: "invalid-request" }, 400);
  }

  var problem = validateContact(body);
  if (problem === "ignored") {
    return json({ ok: true }, 200);
  }
  if (problem) {
    return json({ ok: false, error: problem }, 400);
  }
  var bot = await recaptchaProblem(env, request, body.recaptcha_token, "contact");
  if (bot) return json({ ok: false, error: bot }, 400);

  var toGoogle = await sendToGoogle(env, {
    type: "contact",
    subject: headerSafe(body.subject).slice(0, 80),
    name: headerSafe(body.name).slice(0, 120),
    email: headerSafe(body.email).slice(0, 200),
    phone: headerSafe(body.phone).slice(0, 40),
    message: String(body.message || "").trim().slice(0, 4000),
  });
  if (toGoogle) return json({ ok: true }, 200);

  if (!env.RESEND_API_KEY) {
    return json({ ok: false, error: "send-failed" }, 500);
  }

  var resendResponse;
  try {
    resendResponse = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + env.RESEND_API_KEY,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(buildEmail(body)),
    });
  } catch (err) {
    return json({ ok: false, error: "send-failed" }, 500);
  }

  if (!resendResponse.ok) {
    return json({ ok: false, error: "send-failed" }, 500);
  }

  return json({ ok: true }, 200);
}

// ---------------------------------------------------------------- reCAPTCHA v3
// Checks the token from the page when RECAPTCHA_SECRET is set (Worker secret).
// With no secret set, forms keep working without the check.
var RECAPTCHA_MIN_SCORE = 0.5;
var RECAPTCHA_HOSTS = ["im50show.com", "www.im50show.com"];
// If set to true, a genuine-looking token that Google rejects is let through (logged).
// Only useful while troubleshooting a key/secret mismatch.
var RECAPTCHA_SOFT_FAIL = false;
var recaptchaNote = "";

async function recaptchaProblem(env, request, token, action) {
  recaptchaNote = "off";
  if (!env.RECAPTCHA_SECRET) return null;
  token = String(token || "");
  if (!token) return "recaptcha-missing";
  var form = new URLSearchParams();
  form.set("secret", env.RECAPTCHA_SECRET);
  form.set("response", token);
  var ip = request.headers.get("CF-Connecting-IP");
  if (ip) form.set("remoteip", ip);
  try {
    var r = await fetch("https://www.google.com/recaptcha/api/siteverify", { method: "POST", body: form });
    var data = await r.json();
    var codes = data["error-codes"] || [];
    recaptchaNote = data.success ? "ok score=" + data.score + " action=" + data.action : "fail " + codes.join(",");
    if (!data.success) {
      // A setup problem on our side (wrong or missing secret) shouldn't lose real messages.
      if (codes.indexOf("invalid-input-secret") !== -1 || codes.indexOf("missing-input-secret") !== -1) {
        console.log("reCAPTCHA secret problem: " + codes.join(","));
        return null;
      }
      if (RECAPTCHA_SOFT_FAIL && codes.indexOf("invalid-input-response") !== -1 && token.length > 100) {
        console.log("reCAPTCHA soft-fail: " + codes.join(","));
        return null;
      }
      return "recaptcha-failed:" + (codes.join(",") || "unknown");
    }
    if (data.action && data.action !== action) return "recaptcha-failed:action";
    if (data.hostname && RECAPTCHA_HOSTS.indexOf(data.hostname) === -1) return "recaptcha-failed:hostname";
    if (typeof data.score === "number" && data.score < RECAPTCHA_MIN_SCORE) return "recaptcha-low-score";
    return null;
  } catch (err) {
    // If Google can't be reached, let the message through rather than lose it.
    return null;
  }
}

function withRecaptchaNote(response) {
  if (!recaptchaNote) return response;
  var r = new Response(response.body, response);
  r.headers.set("X-Recaptcha-Check", recaptchaNote);
  recaptchaNote = "";
  return r;
}

// ---------------------------------------------------------------- Google (Sheets + Gmail)
// When the Worker secret APPS_SCRIPT_URL is set, form data goes to the Google Apps Script
// web app in the "I'M 50! Show – Website" Sheet (see tools/google-apps-script/Code.gs).
// If Google can't be reached, the Resend path below is used so nothing is lost.
async function sendToGoogle(env, payload) {
  if (!env.APPS_SCRIPT_URL) return false;
  try {
    var r = await fetch(env.APPS_SCRIPT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      redirect: "follow",
    });
    var data = await r.json().catch(function () { return null; });
    return !!(data && data.ok);
  } catch (err) {
    return false;
  }
}

// ---------------------------------------------------------------- shared
async function readJson(request) {
  if (request.method !== "POST") return { error: json({ ok: false, error: "method-not-allowed" }, 405, { Allow: "POST" }) };
  try {
    return { body: await request.json() };
  } catch (err) {
    return { error: json({ ok: false, error: "invalid-request" }, 400) };
  }
}

async function sendMail(env, payload) {
  if (!env.RESEND_API_KEY) return false;
  try {
    var r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return r.ok;
  } catch (err) {
    return false;
  }
}

function simpleEmail(heading, rows) {
  var text = [heading, ""].concat(rows.map(function (r) { return r[0] + ": " + r[1]; })).join("\n");
  var html =
    '<!DOCTYPE html><html><body style="margin:0;padding:24px;background:#f4f5f5;font-family:system-ui,-apple-system,sans-serif;font-size:16px;line-height:1.5;color:#1a1a1a;">' +
    '<div style="max-width:640px;margin:0 auto;background:#fff;border-radius:16px;padding:32px;">' +
    '<h1 style="margin:0 0 20px;font-size:22px;">' + escapeHtml(heading) + "</h1>" +
    rows.map(function (r) {
      return '<p style="margin:0 0 14px;"><strong>' + escapeHtml(r[0]) + ":</strong><br>" + escapeHtml(r[1]).replace(/\n/g, "<br>") + "</p>";
    }).join("") +
    "</div></body></html>";
  return { text: text, html: html };
}

// ---------------------------------------------------------------- guest pitch (/api/guest)
async function handleGuest(request, env) {
  var read = await readJson(request);
  if (read.error) return read.error;
  var b = read.body || {};
  if (String(b.website || "").trim() !== "") return json({ ok: true }, 200);
  var name = headerSafe(b.name).slice(0, 120);
  var email = headerSafe(b.email).slice(0, 200);
  var location = headerSafe(b.location).slice(0, 120);
  var link = headerSafe(b.link).slice(0, 300);
  var story = String(b.story || "").trim().slice(0, 4000);
  if (!name) return json({ ok: false, error: "invalid-name" }, 400);
  if (!isEmail(email)) return json({ ok: false, error: "invalid-email" }, 400);
  if (!story) return json({ ok: false, error: "invalid-story" }, 400);
  var bot = await recaptchaProblem(env, request, b.recaptcha_token, "guest");
  if (bot) return json({ ok: false, error: bot }, 400);
  if (await sendToGoogle(env, { type: "guest", name: name, email: email, location: location, link: link, story: story })) {
    return json({ ok: true }, 200);
  }
  var body = simpleEmail("New guest pitch — The I'M 50! Show", [
    ["Name", name], ["Email", email], ["Based in", location || "—"], ["Link", link || "—"],
    ["Their 50+ story / topic", story], ["Submitted", formatSubmittedAest(new Date())],
  ]);
  var ok = await sendMail(env, {
    from: CONTACT_FROM, to: [CONTACT_TO], reply_to: email,
    subject: "I'M 50! Show — Guest pitch — " + name, text: body.text, html: body.html,
  });
  return ok ? json({ ok: true }, 200) : json({ ok: false, error: "send-failed" }, 500);
}

// ---------------------------------------------------------------- episode alerts (/api/subscribe)
// Saves the person as a Resend contact (in the segment RESEND_SEGMENT_ID when that is set).
// If Resend can't save it, the sign-up is emailed to Paul instead so nobody is lost.
async function handleSubscribe(request, env) {
  var read = await readJson(request);
  if (read.error) return read.error;
  var b = read.body || {};
  if (String(b.website || "").trim() !== "") return json({ ok: true }, 200);
  var first = headerSafe(b.first_name).slice(0, 80);
  var email = headerSafe(b.email).slice(0, 200).toLowerCase();
  if (!first) return json({ ok: false, error: "invalid-name" }, 400);
  if (!isEmail(email)) return json({ ok: false, error: "invalid-email" }, 400);
  var bot = await recaptchaProblem(env, request, b.recaptcha_token, "subscribe");
  if (bot) return json({ ok: false, error: bot }, 400);
  var page = "";
  try { page = new URL(request.headers.get("Referer") || "").pathname; } catch (err) {}
  if (await sendToGoogle(env, { type: "subscribe", first_name: first, email: email, page: page })) {
    return json({ ok: true }, 200);
  }

  var saved = false;
  if (env.RESEND_API_KEY) {
    var contact = { email: email, first_name: first, unsubscribed: false };
    if (env.RESEND_SEGMENT_ID) contact.segments = [{ id: env.RESEND_SEGMENT_ID }];
    try {
      var r = await fetch("https://api.resend.com/contacts", {
        method: "POST",
        headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
        body: JSON.stringify(contact),
      });
      // 409 = already on the list, which is fine.
      saved = r.ok || r.status === 409;
    } catch (err) {
      saved = false;
    }
  }
  if (saved) return json({ ok: true }, 200);

  var body = simpleEmail("New episode-alert sign-up (not saved to the list)", [
    ["First name", first], ["Email", email], ["Submitted", formatSubmittedAest(new Date())],
    ["Note", "Resend couldn't add this person to the mailing list, so it was emailed instead. Add them manually."],
  ]);
  var mailed = await sendMail(env, {
    from: CONTACT_FROM, to: [CONTACT_TO], reply_to: email,
    subject: "I'M 50! Show — Episode alert sign-up — " + first, text: body.text, html: body.html,
  });
  return mailed ? json({ ok: true }, 200) : json({ ok: false, error: "send-failed" }, 500);
}

// Old episode addresses (/episodes/podcast/...) moved to /episodes/...
function movedEpisodePath(pathname) {
  if (pathname === "/episodes/podcast" || pathname === "/episodes/podcast/") return "/episodes/";
  if (pathname === "/privacy-terms" || pathname === "/privacy-terms/") return "/";
  var m = pathname.match(/^\/episodes\/podcast\/([a-z0-9-]+)\/?$/);
  return m ? "/episodes/" + m[1] + "/" : null;
}

export default {
  async fetch(request, env) {
    var url = new URL(request.url);
    // The contact API answers on every attached domain, so nothing posts into a redirect.
    if (isContactApi(url.pathname)) {
      return withRecaptchaNote(await handleContact(request, env));
    }
    if (url.pathname === "/api/guest" || url.pathname === "/api/guest/") {
      return withRecaptchaNote(await handleGuest(request, env));
    }
    if (url.pathname === "/api/subscribe" || url.pathname === "/api/subscribe/") {
      return withRecaptchaNote(await handleSubscribe(request, env));
    }
    var oldHost = shouldRedirectHost(url.hostname);
    if (isRetiredThingsPath(url.pathname)) {
      var guest = oldHost ? canonicalUrl(url, "/guest/") : new URL("/guest/", url.origin).toString();
      return redirect(guest);
    }
    var moved = movedEpisodePath(url.pathname);
    if (moved) {
      return redirect(oldHost ? canonicalUrl(url, moved) : new URL(moved, url.origin).toString());
    }
    if (oldHost) {
      return redirect(canonicalUrl(url));
    }
    return env.ASSETS.fetch(request);
  },
};
