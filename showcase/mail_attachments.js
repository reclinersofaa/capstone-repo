/* mail_attachments.js: renders attachment METADATA (name|mime|size_kb) as a mail-client
   style attachment card. Display only: there is no file, no link and nothing to click.
   Shared by emails.html, live.html and quiz.html so every page shows attachments alike.

   MailAtt.html(attachments, {flagged: bool, reason: fn(att) -> string})
     flagged=false  neutral card (use before the label is revealed: quiz question, unscored)
     flagged=true   card styled like the "suspicious attachment" cue highlight, reason as tooltip
*/
(function () {
  var KIND = [
    [/^pdf$/, 'PDF', '#c5221f'],
    [/^(doc|docx|docm|dotm|rtf|wpd)$/, 'DOC', '#185abc'],
    [/^(xls|xlsx|xlsm|xlam|csv)$/, 'XLS', '#137333'],
    [/^(ppt|pptx|pptm)$/, 'PPT', '#c26401'],
    [/^(zip|7z|rar|gz|tar|cab)$/, 'ZIP', '#5f6368'],
    [/^(iso|img|vhd|vhdx)$/, 'ISO', '#5f6368'],
    [/^(html|htm|shtml|svg)$/, 'HTML', '#b06000'],
    [/^(exe|scr|com|pif|bat|cmd|msi)$/, 'EXE', '#3c4043'],
    [/^(js|jse|vbs|wsf|hta|ps1|jar)$/, 'SCRIPT', '#3c4043'],
    [/^lnk$/, 'LNK', '#3c4043'],
    [/^(jpg|jpeg|png|gif|tif|tiff)$/, 'IMG', '#8430ce'],
    [/^(txt|dat|msg|eml)$/, 'TXT', '#5f6368']
  ];
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function parse(s) {
    return String(s || '').split(';').filter(Boolean).map(function (x) {
      var p = x.split('|');
      return { name: p[0], mime: p[1] || '', kb: p[2] || '' };
    });
  }
  function kind(name) {
    var ext = (String(name).split('.').pop() || '').toLowerCase();
    for (var i = 0; i < KIND.length; i++) if (KIND[i][0].test(ext)) return { ext: ext, tag: KIND[i][1], color: KIND[i][2] };
    return { ext: ext, tag: ext.toUpperCase().slice(0, 4) || 'FILE', color: '#5f6368' };
  }
  function size(kb) {
    var n = parseInt(kb, 10);
    if (!n && n !== 0) return '';
    return n >= 1024 ? (n / 1024).toFixed(1) + ' MB' : n + ' KB';
  }
  function card(a, opts) {
    var k = kind(a.name), sz = size(a.kb);
    var reason = opts.flagged && opts.reason ? opts.reason(a) : '';
    var label = 'Attachment ' + a.name + (sz ? ', ' + sz : '') + ' (file name only, no file is attached)';
    return '<div class="att-card' + (opts.flagged ? ' is-flagged' : '') + '" role="group" aria-label="' + esc(label) + '"' +
      ' title="' + esc(reason ? 'Attachment looks dangerous: ' + reason : 'File name only. No file is attached.') + '">' +
      '<span class="att-ico" style="--att-c:' + k.color + '" aria-hidden="true"><span>' + esc(k.tag) + '</span></span>' +
      '<span class="att-meta"><span class="att-name">' + esc(a.name) + '</span>' +
      '<span class="att-sub">' + esc('.' + k.ext) + (sz ? ' · ' + esc(sz) : '') + '</span>' +
      (reason ? '<span class="att-why">' + esc(reason) + '</span>' : '') + '</span></div>';
  }
  function html(s, opts) {
    opts = opts || {};
    var items = parse(s);
    if (!items.length) return '';
    return '<div class="att-head"><span aria-hidden="true">&#128206;</span> ' + items.length +
      (items.length === 1 ? ' attachment' : ' attachments') + '</div>' +
      '<div class="att-list">' + items.map(function (a) { return card(a, opts); }).join('') + '</div>';
  }
  window.MailAtt = { parse: parse, html: html };
})();
