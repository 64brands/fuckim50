/**
 * The I'M 50! Show — website forms → Google Sheets + Gmail
 *
 * Lives inside the Google Sheet "I'M 50! Show – Website" (Extensions → Apps Script).
 * Deployed as a Web app (Execute as: Me, Who has access: Anyone).
 * The im50show.com Worker posts form data here; the Web app URL is stored in
 * Cloudflare as the secret APPS_SCRIPT_URL (never put it in the public repo).
 *
 * Tabs:
 *   Episode alerts   – the mailing list (kept as the FIRST tab so Gmail mail merge can use it)
 *   Guest pitches    – Be a Guest form
 *   Contact messages – Contact form
 */

var NOTIFY_TO = 'paul@64.com.au';
var TIMEZONE = 'Australia/Brisbane';

var TABS = {
  subscribe: { name: 'Episode alerts', headers: ['First name', 'Email', 'Signed up', 'Page'] },
  guest: { name: 'Guest pitches', headers: ['Received', 'Name', 'Email', 'Based in', 'Link', 'Story / topic'] },
  contact: { name: 'Contact messages', headers: ['Received', 'Enquiry type', 'Name', 'Email', 'Phone', 'Message'] }
};

/** Run once from the editor: creates the three tabs with headings. Safe to run again. */
function setup() {
  var ss = SpreadsheetApp.getActive();
  ['subscribe', 'guest', 'contact'].forEach(function (key, i) {
    var t = TABS[key];
    var sh = ss.getSheetByName(t.name) || ss.insertSheet(t.name);
    sh.getRange(1, 1, 1, t.headers.length).setValues([t.headers]).setFontWeight('bold');
    sh.setFrozenRows(1);
    ss.setActiveSheet(sh);
    ss.moveActiveSheet(i + 1);
  });
  var blank = ss.getSheetByName('Sheet1');
  if (blank && blank.getLastRow() === 0 && ss.getSheets().length > 1) ss.deleteSheet(blank);
  ss.setActiveSheet(ss.getSheetByName(TABS.subscribe.name));
  return 'Set up: ' + ss.getSheets().map(function (s) { return s.getName(); }).join(', ');
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    var d = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    var type = String(d.type || '');
    if (!TABS[type]) return reply({ ok: false, error: 'unknown-type' });
    lock.waitLock(10000);
    if (type === 'subscribe') return reply(addSubscriber(d));
    if (type === 'guest') return reply(addGuest(d));
    return reply(addContact(d));
  } catch (err) {
    return reply({ ok: false, error: String(err && err.message || err) });
  } finally {
    try { lock.releaseLock(); } catch (ignore) {}
  }
}

/** A quick check that the Web app is up (open the URL in a browser). */
function doGet() {
  return reply({ ok: true, service: "I'M 50! Show website forms" });
}

function addSubscriber(d) {
  var email = clean(d.email).toLowerCase();
  var first = clean(d.first_name);
  if (!email || email.indexOf('@') < 1) return { ok: false, error: 'invalid-email' };
  var sh = sheet('subscribe');
  var last = sh.getLastRow();
  if (last > 1) {
    var existing = sh.getRange(2, 2, last - 1, 1).getValues();
    for (var i = 0; i < existing.length; i++) {
      if (String(existing[i][0]).toLowerCase() === email) return { ok: true, existing: true };
    }
  }
  sh.appendRow([safe(first), safe(email), now(), safe(clean(d.page))]);
  return { ok: true };
}

function addGuest(d) {
  var row = [now(), clean(d.name), clean(d.email), clean(d.location), clean(d.link), clean(d.story)];
  sheet('guest').appendRow(row.map(safe));
  notify("I'M 50! Show — Guest pitch — " + row[1], 'New guest pitch', [
    ['Name', row[1]], ['Email', row[2]], ['Based in', row[3] || '—'], ['Link', row[4] || '—'],
    ['Their 50+ story / topic', row[5]], ['Received', row[0]]
  ], row[2]);
  return { ok: true };
}

function addContact(d) {
  var row = [now(), clean(d.subject), clean(d.name), clean(d.email), clean(d.phone), clean(d.message)];
  sheet('contact').appendRow(row.map(safe));
  notify("I'M 50! Show — " + (row[1] || 'Contact') + ' — ' + row[2], 'New website message', [
    ['Enquiry type', row[1]], ['Name', row[2]], ['Email', row[3]], ['Phone', row[4] || '—'],
    ['Message', row[5]], ['Received', row[0]]
  ], row[3]);
  return { ok: true };
}

// ---------------------------------------------------------------- helpers
function sheet(key) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(TABS[key].name);
  if (!sh) { setup(); sh = ss.getSheetByName(TABS[key].name); }
  return sh;
}

function notify(subject, heading, rows, replyTo) {
  var html = '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#1E2430">' +
    '<h2 style="margin:0 0 16px;color:#0B1B3D">' + esc(heading) + '</h2>' +
    rows.map(function (r) {
      return '<p style="margin:0 0 12px"><strong>' + esc(r[0]) + ':</strong><br>' + esc(r[1]).replace(/\n/g, '<br>') + '</p>';
    }).join('') +
    '<p style="margin:20px 0 0;color:#5A6475;font-size:13px">Saved in the "I\'M 50! Show – Website" Google Sheet.</p></div>';
  var text = heading + '\n\n' + rows.map(function (r) { return r[0] + ': ' + r[1]; }).join('\n');
  var opts = { to: NOTIFY_TO, subject: subject, body: text, htmlBody: html, name: "I'M 50! Show website" };
  if (replyTo && replyTo.indexOf('@') > 0) opts.replyTo = replyTo;
  MailApp.sendEmail(opts);
}

function reply(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function now() {
  return Utilities.formatDate(new Date(), TIMEZONE, 'yyyy-MM-dd HH:mm');
}

function clean(v) {
  return String(v == null ? '' : v).replace(/\u0000/g, '').trim().slice(0, 4000);
}

/** Stop anything that looks like a spreadsheet formula from running. */
function safe(v) {
  v = String(v == null ? '' : v);
  return /^[=+\-@]/.test(v) ? "'" + v : v;
}

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
  });
}
