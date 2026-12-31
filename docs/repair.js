/* ============================================================================
   repair.js —— 全站「高级 · 诊断与一键修复」
   ----------------------------------------------------------------------------
   解决什么问题：GitHub Pages 会缓存 index.html / 各页 HTML 与脚本（约 5 分钟，
   浏览器可能更久）。于是出现「明明说有新音频 UI，我这边还是旧的」「朗读条不出现」
   这种情况。以前只能让用户自己 Ctrl+F5 / 清缓存，还容易把有用的本地数据一起清掉。

   这个脚本提供：
     1) 右下角（手机在左下）一个 🔧 按钮 → 高级面板
     2) 自动版本比对：本页加载的 repair.js 版本 vs 服务器上最新版本，
        不一致就在顶部弹一条「发现新版本 · 点我更新」
     3) 一键修复：只清「可以重建的浏览器缓存」（Cache Storage / Service Worker /
        sessionStorage），**永远不动 localStorage 里的设置与进度**
        （音色 gj_voice、倍速 gj_rate、高亮开关 apAnnot、各页模式、
         语法满分译文「已看」进度 gj_gm_seen … 全部保留）
     4) 诊断表：数据是否加载、朗读控件是否存在、音频能否取到、缓存里有什么
     5) 彻底重置：单独一个按钮 + 二次确认，会列出将被删的键（默认不用它）

   加载方式：由 scripts/inject_repair.py 自动注入到每个页面：
     <script src="repair.js?v=<版本>" defer></script>
   ========================================================================== */
(function () {
  'use strict';

  var REPAIR_VERSION = '2026-12-25d';       /* 注入脚本会读这一行来打 ?v= 版本号 */

  /* ---------- 小工具 ---------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function ce(t, cls, txt) { var e = document.createElement(t); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function safe(fn, dflt) { try { return fn(); } catch (e) { return dflt; } }
  function cnt(x) {            /* 数组 / {items:[…]} / {points:[…]} / 普通对象 都能数 */
    if (!x) return 0;
    if (Array.isArray(x)) return x.length;
    if (typeof x === 'object') {
      if (Array.isArray(x.items)) return x.items.length;
      if (Array.isArray(x.points)) return x.points.length;
      return Object.keys(x).length;
    }
    return 0;
  }
  function bytes(n) { return n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? (n / 1024).toFixed(1) + ' KB' : n + ' B'; }

  /* ---------- 本地数据：哪些是「该留的」 ---------- */
  var KEEP_PREFIX = ['gj_'];                         /* 我们自己的设置/进度，一律保留 */
  var KEEP_KEYS = ['apAnnot', 'finalMode', 'lessonMode', 'vfMode'];  /* 老键名也要留 */
  function isKeep(k) {
    if (KEEP_KEYS.indexOf(k) >= 0) return true;
    for (var i = 0; i < KEEP_PREFIX.length; i++) if (k.indexOf(KEEP_PREFIX[i]) === 0) return true;
    return false;
  }
  function lsKeys() {
    var out = [];
    return safe(function () {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i), v = localStorage.getItem(k) || '';
        out.push({ k: k, v: v, n: k.length + v.length, keep: isKeep(k) });
      }
      out.sort(function (a, b) { return a.k < b.k ? -1 : 1; });
      return out;
    }, out);
  }

  /* ---------- 版本比对 ---------- */
  var LOADED_V = safe(function () {
    var cs = document.currentScript;
    if (!cs) {
      var ss = document.querySelectorAll('script[src*="repair.js"]');
      cs = ss[ss.length - 1];
    }
    return new URL(cs.src, location.href).searchParams.get('v') || '?';
  }, '?');

  function probeLatest() {
    if (location.protocol === 'file:') return Promise.resolve({ ok: false, why: '本地文件（file://）不检查版本' });
    var url = 'repair.js?probe=' + Date.now();
    return fetch(url, { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); })
      .then(function (t) {
        var m = t.match(/REPAIR_VERSION\s*=\s*'([^']+)'/);
        if (!m) return { ok: false, why: '服务器版本号读不到' };
        return { ok: true, latest: m[1], stale: m[1] !== LOADED_V };
      })
      .catch(function (e) { return { ok: false, why: '取不到最新版本（断网 / 跨域）' + e.message }; });
  }

  /* ---------- 诊断 ---------- */
  function diag() {
    var P = window.PLAN || {};
    var rows = [];
    function add(name, ok, note) { rows.push({ name: name, ok: ok, note: note == null ? '' : String(note) }); }

    add('页面版本 repair.js', !!LOADED_V && LOADED_V !== '?', 'v=' + LOADED_V);

    /* 各页数据是否就位 */
    if (document.querySelector('.lesson-audio') || document.querySelector('.ap-audio') || document.body.dataset.page !== undefined) { /* 占位，不判断 */ }
    /* 只有「本来就要用 PLAN 数据」的页面才检查数据（<meta name="gj-needs-plan">），
       免得在语法页/考场速写本这种单文件页上误报「注意」。 */
    var needPlan = !!document.querySelector('meta[name="gj-needs-plan"]');
    var hasPlan = !!window.PLAN;
    if (needPlan || hasPlan) {
      add('数据文件 window.PLAN', hasPlan, hasPlan ? Object.keys(P).length + ' 个数据集' : '没加载（data.js / lessons.js / exam-points.js）');
      if (P.voices) add('音色清单 PLAN.voices', cnt(P.voices) > 0, cnt(P.voices) + ' 个音色');
      if (P.lessons) add('课文 PLAN.lessons', cnt(P.lessons) > 0, cnt(P.lessons) + ' 篇');
      if (P.examPts) add('考点 PLAN.examPts', cnt(P.examPts) > 0, cnt(P.examPts) + ' 处');
      if (P.voiceManifest) add('音频清单 voiceManifest', true, Object.keys(P.voiceManifest).length + ' 个版本');
      if (P.fullmark) add('满分译文 PLAN.fullmark', cnt(P.fullmark) > 0,
        Object.keys(P.fullmark).filter(function (k) { return k.indexOf('_') !== 0; }).length + ' 份 · ' +
        Object.keys(P.fullmark).filter(function (k) { return k.indexOf('_') !== 0 && Array.isArray(P.fullmark[k]); })
          .reduce(function (n, k) { return n + P.fullmark[k].length; }, 0) + ' 句');
    }

    /* 朗读 UI：只在本页「本来就有朗读」的页面上检查（页面 <meta name="gj-audio-ui" content="v1">） */
    var wantAudio = !!document.querySelector('meta[name="gj-audio-ui"]');
    var audioEls = document.querySelectorAll('audio');
    var audioBox = document.querySelectorAll('.lesson-audio,.ap-audio');
    var uiVer = window.GJ_AUDIO_UI || '';
    if (wantAudio) {
      add('朗读控件（播放器代码）', uiVer ? true : false,
          uiVer ? '已加载 · GJ_AUDIO_UI=' + uiVer : '缺：本页脚本是旧版 → 点「一键修复并更新」');
      add('页面上的朗读条', true, audioBox.length + ' 条 · ' + audioEls.length + ' 个 <audio>');
    }

    /* 音频能否取到（第一个 audio 的 src 做 HEAD） */
    var first = audioEls[0] && (audioEls[0].getAttribute('src') || '');
    if (first && location.protocol !== 'file:') {
      add('音频可访问性', null, '正在测 ' + first + ' …');
    } else if (first) {
      add('音频可访问性', null, '本地文件模式，跳过');
    }

    /* 缓存 */
    add('Cache Storage', !!window.caches, window.caches ? '（诊断时会列出）' : '浏览器不支持');
    add('Service Worker', !!navigator.serviceWorker, navigator.serviceWorker && navigator.serviceWorker.controller ? '有 SW 在控管（可能是旧版本来源）' : '无 SW');

    /* 本地数据 */
    var ks = lsKeys();
    add('本地设置/进度', true, ks.length + ' 项（' + ks.filter(function (x) { return x.keep; }).length + ' 项属「保留」）');

    return { rows: rows, firstAudio: first, ls: ks };
  }

  /* ---------- 修复动作 ---------- */
  function bustUrl(extraSearch) {
    var u = new URL(location.href);
    u.searchParams.set('v', Date.now().toString(36));
    if (extraSearch) Object.keys(extraSearch).forEach(function (k) { u.searchParams.set(k, extraSearch[k]); });
    return u.toString();           /* hash 原样保留，SPA 路由不会被踢出去 */
  }

  function clearRebuildable() {
    var tasks = [];
    if (window.caches && caches.keys) {
      tasks.push(caches.keys().then(function (ks) {
        return Promise.all(ks.map(function (k) { return caches.delete(k); })).then(function () { return '清掉 ' + ks.length + ' 个缓存空间'; });
      }).catch(function () { return 'Cache Storage 清理失败（忽略）'; }));
    }
    if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
      tasks.push(navigator.serviceWorker.getRegistrations().then(function (rs) {
        return Promise.all(rs.map(function (r) { return r.unregister(); })).then(function () { return '注销 ' + rs.length + ' 个 Service Worker'; });
      }).catch(function () { return 'SW 注销失败（忽略）'; }));
    }
    var log = [];
    safe(function () { sessionStorage.clear(); log.push('清空 sessionStorage'); });
    return Promise.all(tasks).then(function (xs) { return log.concat(xs.filter(Boolean)); });
  }

  /* 一键修复：只清可重建缓存 → 带版本参数重新载入（本地设置/进度原样保留） */
  function fix() {
    var keep = lsKeys().filter(function (x) { return x.keep; }).map(function (x) { return x.k; });
    return clearRebuildable().then(function (log) {
      if (keep.length) log.push('保留本地设置：' + keep.join('、'));
      log.push('重新载入（带新版本参数，绕过缓存）');
      say(log.join(' · '));
      setTimeout(function () { location.replace(bustUrl()); }, 400);
      return log;
    });
  }

  /* 彻底重置：连 localStorage 一起清（默认不点它） */
  function hardReset() {
    var ks = lsKeys();
    var msg = '这会删掉下面这些本地数据，且不能撤销：\n\n' +
      (ks.length ? ks.map(function (x) { return '· ' + x.k + '（' + bytes(x.n) + '）' + (x.keep ? ' ★设置/进度' : '') }).join('\n') : '（没有本地数据）') +
      '\n\n确定要彻底重置吗？\n（只想让页面变成最新版，请点「一键修复」，那样会保留这些数据。）';
    if (!confirm(msg)) return Promise.resolve([]);
    safe(function () { localStorage.clear(); });
    return clearRebuildable().then(function (log) {
      log.unshift('已清空全部 localStorage');
      return new Promise(function (res) { setTimeout(function () { location.replace(bustUrl()); res(log); }, 400); });
    });
  }

  /* ---------- UI ---------- */
  var CSS = ''
    + '.rpr-btn{position:fixed;left:14px;bottom:14px;z-index:90;width:44px;height:44px;border-radius:50%;'
    + 'border:1px solid #d6deec;background:#fff;color:#2f6fed;font-size:19px;line-height:1;cursor:pointer;'
    + 'box-shadow:0 6px 18px rgba(20,30,60,.18);font-family:inherit}'
    + '.rpr-btn:hover{background:#eef3ff}'
    + '.rpr-btn.has-new{background:#fff3d6;border-color:#e5b955;color:#a8801a;animation:rprPulse 1.6s ease-in-out infinite}'
    + '@keyframes rprPulse{0%,100%{box-shadow:0 6px 18px rgba(20,30,60,.18)}50%{box-shadow:0 0 0 8px rgba(229,185,85,.22)}}'
    + '.rpr-mask{position:fixed;inset:0;background:rgba(12,18,32,.55);z-index:95;display:none}'
    + '.rpr-mask.on{display:block}'
    + '.rpr-panel{position:fixed;z-index:96;left:50%;top:50%;transform:translate(-50%,-50%);width:min(560px,94vw);'
    + 'max-height:86vh;overflow:auto;background:#fff;border-radius:16px;box-shadow:0 20px 60px rgba(10,16,32,.35);'
    + 'font:14px/1.7 "Noto Serif CJK SC",-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#1b2230;display:none}'
    + '.rpr-panel.on{display:block}'
    + '.rpr-hd{display:flex;align-items:center;gap:8px;padding:14px 16px 10px;border-bottom:1px solid #eef1f6;position:sticky;top:0;background:#fff}'
    + '.rpr-hd b{font-size:15.5px}'
    + '.rpr-hd .x{margin-left:auto;border:0;background:#f1f4fa;border-radius:8px;width:30px;height:30px;font-size:16px;cursor:pointer;color:#5b6880}'
    + '.rpr-bd{padding:12px 16px 24px}'
    + '.rpr-sec{font-size:12px;font-weight:700;letter-spacing:.04em;color:#8a94a8;margin:14px 0 6px}'
    + '.rpr-row{display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-bottom:1px dashed #f0f2f7;font-size:13px}'
    + '.rpr-row .n{flex:1 1 auto;color:#39445c}'
    + '.rpr-row .t{flex:0 0 auto;font-size:12px;font-weight:700;padding:0 7px;border-radius:6px}'
    + '.rpr-row .t.ok{background:#e8f7ee;color:#1e7a45}.rpr-row .t.bad{background:#fdeaea;color:#b4242b}'
    + '.rpr-row .t.warn{background:#fff4dd;color:#8a6412}.rpr-row .t.na{background:#f1f4fa;color:#7b8496}'
    + '.rpr-row .note{flex:1 1 100%;color:#6d7789;font-size:12px;word-break:break-all}'
    + '.rpr-btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}'
    + '.rpr-btns button{border-radius:10px;padding:10px 14px;font-size:13.5px;font-weight:700;cursor:pointer;font-family:inherit;border:1px solid #d6deec;background:#fff;color:#1b2230}'
    + '.rpr-btns button.primary{background:#2f6fed;border-color:#2f6fed;color:#fff}'
    + '.rpr-btns button.danger{background:#fff;border-color:#efc0c0;color:#b4242b}'
    + '.rpr-note{font-size:12px;color:#6d7789;margin-top:10px;background:#f7f9fd;border-radius:10px;padding:9px 11px;line-height:1.65}'
    + '.rpr-note b{color:#39445c}'
    + '.rpr-say{font-size:12px;color:#1e7a45;margin-top:8px;white-space:pre-wrap}'
    + '.rpr-banner{position:sticky;top:0;z-index:94;display:flex;align-items:center;gap:10px;flex-wrap:wrap;'
    + 'background:#fff6dd;border-bottom:1px solid #edd9a6;color:#7a5c12;padding:9px 14px;font:13px/1.6 inherit}'
    + '.rpr-banner b{color:#5c4408}'
    + '.rpr-banner button{margin-left:auto;border:1px solid #e0c078;background:#fff;color:#7a5c12;border-radius:8px;padding:6px 11px;font-size:12.5px;font-weight:700;cursor:pointer;font-family:inherit}'
    + '.rpr-banner .dis{border:0;background:none;color:#9a845e;font-size:16px;cursor:pointer;padding:0 4px}'
    + '@media (max-width:520px){.rpr-panel{width:96vw;max-height:90vh}.rpr-btn{left:10px;bottom:10px;width:42px;height:42px}}'
    + '@media print{.rpr-btn,.rpr-mask,.rpr-panel,.rpr-banner{display:none !important}}';

  var els = {};
  function build() {
    if (els.btn) return;
    var st = ce('style'); st.textContent = CSS; document.head.appendChild(st);
    var btn = ce('button', 'rpr-btn', '🔧');
    btn.title = '高级 · 诊断与一键修复（清爽地更新页面，保留我的设置）';
    btn.setAttribute('aria-label', btn.title);
    btn.onclick = open;
    document.body.appendChild(btn);

    var mask = ce('div', 'rpr-mask'); mask.onclick = close;
    var panel = ce('div', 'rpr-panel');
    panel.innerHTML = '<div class="rpr-hd"><b>🔧 高级 · 诊断与一键修复</b>'
      + '<span style="font-size:11.5px;color:#8a94a8">v=' + LOADED_V + '</span>'
      + '<button class="x" aria-label="关闭">✕</button></div><div class="rpr-bd"></div>';
    document.body.appendChild(mask); document.body.appendChild(panel);
    panel.querySelector('.x').onclick = close;
    els = { btn: btn, mask: mask, panel: panel, body: panel.querySelector('.rpr-bd') };
  }

  function open() {
    build();
    els.mask.classList.add('on'); els.panel.classList.add('on');
    render();
  }
  function close() {
    if (!els.mask) return;
    els.mask.classList.remove('on'); els.panel.classList.remove('on');
    if (els.mask) els.mask.onclick = close;
  }
  function say(txt) {
    var s = els.panel && els.panel.querySelector('.rpr-say');
    if (s) s.textContent = txt; else console.log('[repair]', txt);
  }

  function render() {
    var b = els.body; if (!b) return;
    var d = diag();
    var h = '<div class="rpr-note"><b>一键修复做什么：</b>清掉「可以重新下载的东西」——浏览器 Cache Storage、'
      + '可能残留的旧 Service Worker、sessionStorage——然后带上新版本参数重新打开本页。'
      + '<br><b>永远保留：</b>你选的音色、播放倍速、高亮开关、各页浏览模式、语法满分译文「已看」进度等'
      + '（存在 localStorage 的设置与进度，一个都不动）。'
      + '<br>只有你按下红色「彻底重置」并确认，才会删这些。</div>';

    h += '<div class="rpr-sec">自检</div>';
    d.rows.forEach(function (r, i) {
      var cls = r.ok === true ? 'ok' : r.ok === false ? 'bad' : 'warn';
      var txt = r.ok === true ? '正常' : r.ok === false ? '注意' : '检测中';
      h += '<div class="rpr-row"><span class="n">' + r.name + '</span>'
        + '<span class="t ' + cls + '">' + txt + '</span>'
        + (r.note ? '<span class="note" data-i="' + i + '">' + r.note + '</span>' : '') + '</div>';
    });

    var keeps = d.ls.filter(function (x) { return x.keep; });
    var others = d.ls.filter(function (x) { return !x.keep; });
    h += '<div class="rpr-sec">保留中的本地数据（' + keeps.length + ' 项）</div>';
    h += keeps.length
      ? keeps.map(function (x) { return '<div class="rpr-row"><span class="n">' + x.k + '</span><span class="t ok">保留</span><span class="note">' + bytes(x.n) + '</span></div>'; }).join('')
      : '<div class="rpr-row"><span class="n">（还没有设置项，第一次选择音色后才会有）</span></div>';
    if (others.length) {
      h += '<div class="rpr-sec">其他本地项（' + others.length + ' 项，非设置）</div>'
        + others.map(function (x) { return '<div class="rpr-row"><span class="n">' + x.k + '</span><span class="t na">' + bytes(x.n) + '</span></div>'; }).join('');
    }

    h += '<div class="rpr-btns">'
      + '<button class="primary" data-act="fix">🩹 一键修复并更新（保留我的设置）</button>'
      + '<button data-act="cache">🧹 只清页面缓存</button>'
      + '<button data-act="copy">📋 复制诊断信息</button>'
      + '<button class="danger" data-act="reset">🧨 彻底重置（含设置）</button>'
      + '</div><div class="rpr-say"></div>';
    b.innerHTML = h;

    b.querySelectorAll('[data-act]').forEach(function (x) {
      x.onclick = function () {
        var a = x.getAttribute('data-act');
        if (a === 'fix') { x.disabled = true; x.textContent = '修复中…'; fix(); }
        else if (a === 'cache') {
          x.disabled = true; x.textContent = '清理中…';
          clearRebuildable().then(function (log) {
            render();
            say(log.join(' · ') + '\n（页面没重载；要看新版请点「🩹 一键修复并更新」）');
          });
        }
        else if (a === 'copy') {
          var txt = 'repair v=' + LOADED_V + ' · url=' + location.href + '\n'
            + d.rows.map(function (r) { return r.name + '：' + (r.ok === true ? '正常' : r.ok === false ? '注意' : '-') + (r.note ? '（' + r.note + '）' : ''); }).join('\n');
          safe(function () { navigator.clipboard.writeText(txt); });
          say('诊断信息已复制到剪贴板');
        }
        else if (a === 'reset') { x.disabled = true; hardReset(); }
      };
    });

    /* 音频可达性：异步补测（HEAD） */
    if (d.firstAudio && location.protocol !== 'file:') {
      fetch(d.firstAudio, { method: 'HEAD', cache: 'no-store' })
        .then(function (r) {
          var cell = b.querySelector('.rpr-row .note:last-child');
          var rows = b.querySelectorAll('.rpr-row');
          for (var i = 0; i < rows.length; i++) {
            if (rows[i].textContent.indexOf(d.firstAudio) >= 0) {
              var t = rows[i].querySelector('.t');
              t.className = 't ' + (r.ok ? 'ok' : 'bad');
              t.textContent = r.ok ? '正常' : '注意';
              rows[i].querySelector('.note').textContent = d.firstAudio + ' → HTTP ' + r.status;
              break;
            }
          }
        })
        .catch(function () {});
    }
  }

  /* 顶部提示条：服务器版本 ≠ 本地版本 → 一键更新 */
  function banner(latest, msg) {
    if (!document.body) return;
    if (safe(function () { return sessionStorage.getItem('gj_repair_dismiss'); }) === REPAIR_VERSION) return;
    var bar = ce('div', 'rpr-banner');
    bar.innerHTML = '<span>🔄 <b>' + (msg || '服务器已有新版本') + '</b>'
      + (latest ? '（本页 v=' + LOADED_V + ' → 最新 v=' + latest + '）' : '')
      + '。朗读条/新内容没显示，通常就是这里的问题。</span>'
      + '<button data-act="go">立即更新（保留我的设置）</button>'
      + '<button class="dis" aria-label="这次不用">✕</button>';
    bar.querySelector('[data-act="go"]').onclick = function () { fix(); };
    bar.querySelector('.dis').onclick = function () {
      safe(function () { sessionStorage.setItem('gj_repair_dismiss', REPAIR_VERSION); });
      bar.remove();
    };
    document.body.insertBefore(bar, document.body.firstChild);
    if (els.btn) els.btn.classList.add('has-new');
  }

  function wantAudio() { return !!document.querySelector('meta[name="gj-audio-ui"]'); }

  /* ---------- 启动 ---------- */
  function boot() {
    build();
    /* 音频 UI 缺失也能自己发现：本页有朗读条但没绑定函数 → 直接提示更新 */
    setTimeout(function () {
      probeLatest().then(function (r) {
        if (r.ok && r.stale) banner(r.latest);
        else if (!r.ok && wantAudio() && !window.GJ_AUDIO_UI) {
          banner(null, '朗读控件没加载出来，疑似旧缓存');
        }
      });
    }, 1200);
  }

  window.GJ_REPAIR = {
    version: REPAIR_VERSION,
    loadedVersion: LOADED_V,
    diagnose: diag,
    fix: fix,
    hardReset: hardReset,
    clearCache: clearRebuildable,
    open: open
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
