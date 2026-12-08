/**
 * AU Bank Conversational Search Assistant — Embeddable Shadow-DOM SDK
 * Supports Floating Chat Drawer + Ctrl+K / Cmd+K Spotlight Search + Voice Input
 * Drop-in via <script src=".../au-search-widget.js" data-api="/api/chat"></script>
 * or import via npm (@aureka/au-search-widget).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AUSearchAssistant = factory();
    if (typeof document !== "undefined") {
      var current = document.currentScript;
      if (current && current.dataset && current.dataset.autoInit !== "false") {
        var api = current.dataset.api || "/api/chat";
        var startOpen = current.dataset.open === "true";
        if (document.readyState === "loading") {
          document.addEventListener("DOMContentLoaded", function () {
            root.AUSearchAssistant.init({ apiUrl: api, startOpen: startOpen });
          });
        } else {
          root.AUSearchAssistant.init({ apiUrl: api, startOpen: startOpen });
        }
      }
    }
  }
})(typeof globalThis !== "undefined" ? globalThis : window, function () {
  var STYLE_CSS = `
    :host {
      --au-purple: #5b1f69;
      --au-purple-dark: #3e1148;
      --au-orange: #f37021;
      --au-bg: #ffffff;
      --au-surface: #f8f6fa;
      --au-border: #e5dce9;
      --au-text: #1f1626;
      --au-muted: #665870;
      font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      z-index: 2147483000;
      position: fixed;
      bottom: 22px;
      right: 22px;
    }
    * { box-sizing: border-box; }
    .au-launcher-wrap { display: flex; gap: 8px; align-items: center; }
    .au-launcher {
      display: flex; align-items: center; gap: 10px;
      background: linear-gradient(135deg, var(--au-purple), var(--au-purple-dark));
      color: #fff; border: none; border-radius: 999px;
      padding: 12px 18px; cursor: pointer;
      box-shadow: 0 12px 30px rgba(62, 17, 72, 0.34);
      font-size: 14px; font-weight: 600;
    }
    .au-kbd {
      background: rgba(255,255,255,0.2); padding: 2px 6px;
      border-radius: 5px; font-size: 11px; font-weight: 700;
    }
    .au-dot {
      width: 10px; height: 10px; border-radius: 50%;
      background: #4ade80; box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.28);
    }
    .au-panel {
      width: 430px; max-width: calc(100vw - 24px);
      height: 610px; max-height: calc(100vh - 90px);
      background: var(--au-bg); border: 1px solid var(--au-border);
      border-radius: 18px; box-shadow: 0 24px 60px rgba(31, 22, 38, 0.26);
      display: none; flex-direction: column; overflow: hidden; margin-bottom: 12px;
    }
    .au-panel.open { display: flex; }
    .au-panel.spotlight {
      position: fixed; top: 8%; left: 50%; transform: translateX(-50%);
      width: 680px; max-width: calc(100vw - 24px); height: 78vh;
      margin-bottom: 0; z-index: 2147483001;
    }
    .au-backdrop {
      display: none; position: fixed; inset: 0;
      background: rgba(24, 12, 32, 0.48); backdrop-filter: blur(2px);
    }
    .au-backdrop.open { display: block; }
    .au-header {
      background: linear-gradient(135deg, var(--au-purple), var(--au-purple-dark));
      color: #fff; padding: 13px 16px; display: flex;
      justify-content: space-between; align-items: center;
    }
    .au-title { font-size: 15px; font-weight: 700; margin: 0; }
    .au-subtitle { font-size: 11px; opacity: 0.88; margin-top: 2px; }
    .au-hbtns { display: flex; gap: 6px; }
    .au-icon-btn {
      background: rgba(255,255,255,0.16); border: none; color: #fff;
      padding: 4px 8px; border-radius: 8px; cursor: pointer; font-size: 12px;
    }
    .au-trust-bar {
      background: #f2eaf6; color: var(--au-purple-dark); font-size: 11px;
      padding: 6px 12px; border-bottom: 1px solid var(--au-border);
      display: flex; align-items: center; justify-content: space-between; font-weight: 600;
    }
    .au-messages {
      flex: 1; overflow-y: auto; padding: 14px; background: var(--au-surface);
      display: flex; flex-direction: column; gap: 12px;
    }
    .au-msg {
      max-width: 92%; padding: 10px 13px; border-radius: 14px;
      font-size: 13px; line-height: 1.48; color: var(--au-text); word-wrap: break-word;
    }
    .au-msg.user {
      align-self: flex-end; background: var(--au-purple); color: #fff;
      border-bottom-right-radius: 4px;
    }
    .au-msg.bot {
      align-self: flex-start; background: #fff; border: 1px solid var(--au-border);
      border-bottom-left-radius: 4px;
    }
    .au-msg.bot ul { margin: 6px 0 4px 16px; padding: 0; }
    .au-msg.bot li { margin-bottom: 5px; }
    .au-notice {
      background: #fff4ed; border: 1px solid #ffd4b8; color: #9a3412;
      font-size: 11.5px; padding: 7px 10px; border-radius: 8px; margin-bottom: 8px;
    }
    .au-verify-pill {
      display: inline-block; margin-top: 6px; font-size: 11px; font-weight: 700;
      color: #15803d; background: #dcfce7; padding: 2px 8px; border-radius: 999px;
    }
    .au-card {
      margin-top: 8px; border: 1px solid #dfd2e8; border-radius: 10px;
      overflow: hidden; background: #fbf9fc;
    }
    .au-card-title {
      background: #f2eaf6; color: var(--au-purple-dark); font-size: 11.5px;
      font-weight: 700; padding: 6px 10px;
    }
    .au-card table { width: 100%; border-collapse: collapse; font-size: 11.5px; }
    .au-card th, .au-card td {
      padding: 6px 8px; border-top: 1px solid #eadff0; text-align: left; vertical-align: top;
    }
    .au-card th { color: var(--au-muted); font-weight: 700; background: #f8f4fb; }
    .au-citations {
      margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--au-border);
      display: flex; flex-direction: column; gap: 5px;
    }
    .au-citations-label {
      font-size: 10.5px; font-weight: 700; color: var(--au-muted);
      text-transform: uppercase; letter-spacing: 0.4px;
    }
    .au-cite-row { display: flex; flex-direction: column; gap: 4px; }
    .au-cite-bar { display: flex; gap: 6px; align-items: center; }
    .au-cite-link {
      flex: 1; font-size: 11.5px; color: var(--au-purple); text-decoration: none;
      background: #f5eff8; padding: 4px 8px; border-radius: 6px; border: 1px solid #e4d5ec;
    }
    .au-cite-link:hover { background: #eadcf2; }
    .au-quote-btn {
      background: #fff; border: 1px solid #d7c7e2; color: var(--au-purple-dark);
      font-size: 10.5px; padding: 4px 7px; border-radius: 6px; cursor: pointer;
    }
    .au-quote-box {
      display: none; font-size: 11px; color: #3a2f42; background: #fcfafe;
      border-left: 3px solid var(--au-orange); padding: 6px 8px; border-radius: 0 6px 6px 0;
    }
    .au-quote-box.open { display: block; }
    .au-chips {
      display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 12px;
      background: #fff; border-top: 1px solid var(--au-border);
    }
    .au-chip {
      background: #f7f3fa; border: 1px solid #dfd2e8; color: var(--au-purple-dark);
      border-radius: 999px; padding: 5px 10px; font-size: 11.5px; cursor: pointer;
    }
    .au-chip:hover { background: #ede3f4; }
    .au-input-row {
      display: flex; gap: 6px; padding: 10px 12px; background: #fff;
      border-top: 1px solid var(--au-border); align-items: center;
    }
    .au-input {
      flex: 1; border: 1px solid #d4c6dc; border-radius: 10px;
      padding: 9px 11px; font-size: 13px; outline: none;
    }
    .au-input:focus { border-color: var(--au-purple); }
    .au-btn {
      border: none; border-radius: 10px; padding: 9px 12px;
      cursor: pointer; font-size: 13px; font-weight: 600;
    }
    .au-btn-mic { background: #f2eaf6; color: var(--au-purple); }
    .au-btn-send { background: var(--au-orange); color: #fff; }
    .au-btn-send:disabled { opacity: 0.55; cursor: not-allowed; }
  `;

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatBotText(text) {
    var safe = escapeHtml(text);
    safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
    var lines = safe.split("\n");
    var out = [];
    var inList = false;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim();
      if (line.indexOf("- ") === 0) {
        if (!inList) { out.push("<ul>"); inList = true; }
        out.push("<li>" + line.slice(2) + "</li>");
      } else {
        if (inList) { out.push("</ul>"); inList = false; }
        if (line) out.push("<div>" + line + "</div>");
      }
    }
    if (inList) out.push("</ul>");
    return out.join("");
  }

  function renderStructuredCard(card) {
    if (!card || !card.rows || !card.rows.length) return "";
    var cols = Object.keys(card.rows[0]);
    var html = '<div class="au-card"><div class="au-card-title">' + escapeHtml(card.title) + "</div><table><thead><tr>";
    cols.forEach(function (col) {
      html += "<th>" + escapeHtml(col.replace(/_/g, " ").toUpperCase()) + "</th>";
    });
    html += "</tr></thead><tbody>";
    card.rows.forEach(function (r) {
      html += "<tr>";
      cols.forEach(function (col) {
        html += "<td>" + escapeHtml(r[col]) + "</td>";
      });
      html += "</tr>";
    });
    html += "</tbody></table></div>";
    return html;
  }

  function createWidgetInstance(options) {
    options = options || {};
    var apiUrl = options.apiUrl || "/api/v1/chat";
    var brandColor = options.brandColor || "#5b1f69";
    var accentColor = options.accentColor || "#f37021";
    var position = options.position === "bottom-left" ? "bottom-left" : "bottom-right";
    var widgetTitle = options.title || "AU Saarthi • Search Assistant";
    var welcomeText = options.welcomeText ||
      "Namaste! I am <strong>AU Saarthi</strong>. Ask me about AU Bank rates, compare cards (LIT vs Zenith+), calculate savings/FD interest, or check Video KYC — every answer includes verified citations &amp; verbatim evidence.";
    var hostId = "au-search-assistant-host";
    var existing = document.getElementById(hostId);
    if (existing) existing.remove();

    var host = document.createElement("div");
    host.id = hostId;
    document.body.appendChild(host);

    var shadow = host.attachShadow({ mode: "open" });
    var style = document.createElement("style");
    var posCss = position === "bottom-left" ? ":host{left:22px;right:auto;}" : "";
    style.textContent = STYLE_CSS + posCss + ":host{--au-purple:" + brandColor + ";--au-orange:" + accentColor + ";}";
    shadow.appendChild(style);

    var wrapper = document.createElement("div");
    wrapper.innerHTML = `
      <div class="au-backdrop" id="auBackdrop"></div>
      <div class="au-panel ${options.startOpen ? "open" : ""}" id="auPanel" role="dialog" aria-label="AU Bank Conversational Search Assistant">
        <div class="au-header">
          <div>
            <div class="au-title">${escapeHtml(widgetTitle)}</div>
            <div class="au-subtitle">Verified AU Bank Content • Citations &amp; Calculators</div>
          </div>
          <div class="au-hbtns">
            <button class="au-icon-btn" id="auModeBtn" title="Toggle Spotlight Mode">⛶</button>
            <button class="au-icon-btn" id="auClose" title="Close">✕</button>
          </div>
        </div>
        <div class="au-trust-bar">
          <span>✓ Approved Content Only</span>
          <span>Claim-Verified • Ctrl+K</span>
        </div>
        <div class="au-messages" id="auMessages"></div>
        <div class="au-chips" id="auChips"></div>
        <div class="au-input-row">
          <input class="au-input" id="auInput" type="text" placeholder="Ask rates, compare cards, calculate interest..." />
          <button class="au-btn au-btn-mic" id="auMic" title="Voice search">🎤</button>
          <button class="au-btn au-btn-send" id="auSend">Ask</button>
        </div>
      </div>
      <div class="au-launcher-wrap">
        <button class="au-launcher" id="auLauncher">
          <span class="au-dot"></span>
          <span>Ask AU Saarthi</span>
          <span class="au-kbd">Ctrl+K</span>
        </button>
      </div>
    `;
    shadow.appendChild(wrapper);

    var panel = shadow.getElementById("auPanel");
    var backdrop = shadow.getElementById("auBackdrop");
    var launcher = shadow.getElementById("auLauncher");
    var closeBtn = shadow.getElementById("auClose");
    var modeBtn = shadow.getElementById("auModeBtn");
    var messagesEl = shadow.getElementById("auMessages");
    var chipsEl = shadow.getElementById("auChips");
    var inputEl = shadow.getElementById("auInput");
    var sendBtn = shadow.getElementById("auSend");
    var micBtn = shadow.getElementById("auMic");

    var sessionId = "sess-" + Math.random().toString(36).slice(2, 10);
    var history = [];

    function setSpotlight(enable) {
      if (enable) {
        panel.classList.add("open", "spotlight");
        backdrop.classList.add("open");
      } else {
        panel.classList.remove("spotlight");
        backdrop.classList.remove("open");
      }
      if (panel.classList.contains("open")) inputEl.focus();
    }

    function renderChips(list) {
      chipsEl.innerHTML = "";
      (list || []).slice(0, 3).forEach(function (q) {
        var btn = document.createElement("button");
        btn.className = "au-chip";
        btn.textContent = q;
        btn.onclick = function () { submitQuery(q); };
        chipsEl.appendChild(btn);
      });
    }

    function appendMessage(role, htmlContent, data) {
      data = data || {};
      var div = document.createElement("div");
      div.className = "au-msg " + role;
      var inner = "";
      var notice = data.guardrails && data.guardrails.policy_notice && data.guardrails.allowed
        ? data.guardrails.policy_notice : null;
      if (notice) {
        inner += '<div class="au-notice">' + escapeHtml(notice) + "</div>";
      }
      inner += htmlContent;
      if (data.structured_card) {
        inner += renderStructuredCard(data.structured_card);
      }
      if (data.verification && data.verification.faithfulness_verified && data.grounded) {
        var figCount = (data.verification.verified_figures || []).length;
        inner += '<div class="au-verify-pill">✓ Claim-Verified' + (figCount ? " (" + figCount + " figures checked)" : "") + "</div>";
      }
      if (role === "bot" && typeof window !== "undefined" && "speechSynthesis" in window && data.answer) {
        inner += ' <button class="au-quote-btn au-speak-btn" type="button" title="Listen to answer">🔊 Listen</button>';
      }
      var citations = data.citations || [];
      if (citations.length) {
        inner += '<div class="au-citations"><div class="au-citations-label">Verified AU Bank Sources</div>';
        citations.forEach(function (c, idx) {
          var qid = "q-" + Date.now() + "-" + idx;
          inner += '<div class="au-cite-row"><div class="au-cite-bar">' +
            '<a class="au-cite-link" href="' + escapeHtml(c.url) + '" target="_blank" rel="noopener noreferrer">[' +
            c.index + "] " + escapeHtml(c.title) + " ↗</a>" +
            '<button class="au-quote-btn" data-qid="' + qid + '">Evidence</button></div>' +
            '<div class="au-quote-box" id="' + qid + '"><strong>' + escapeHtml(c.section || "Excerpt") +
            "</strong> (Updated " + escapeHtml(c.last_updated || "") + "): “" + escapeHtml(c.snippet || "") + "”</div></div>";
        });
        inner += "</div>";
      }
      div.innerHTML = inner;
      var speakBtn = div.querySelector(".au-speak-btn");
      if (speakBtn) {
        speakBtn.onclick = function () {
          window.speechSynthesis.cancel();
          var utter = new SpeechSynthesisUtterance(String(data.answer).replace(/\*\*/g, "").replace(/\[\d+\]/g, ""));
          utter.lang = "en-IN";
          window.speechSynthesis.speak(utter);
        };
      }
      div.querySelectorAll(".au-quote-btn[data-qid]").forEach(function (b) {
        b.onclick = function () {
          var box = div.querySelector("#" + b.dataset.qid);
          if (box) box.classList.toggle("open");
        };
      });
      messagesEl.appendChild(div);
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    appendMessage("bot", welcomeText);
    renderChips([
      "Calculate annual interest on ₹12 Lakh in AU Savings Account",
      "Compare AU LIT and Zenith+ credit cards",
      "FD ka byaj kitna milta hai senior citizen ko?",
    ]);

    function submitQuery(text) {
      var q = (text || inputEl.value || "").trim();
      if (!q) return;
      inputEl.value = "";
      appendMessage("user", escapeHtml(q));
      sendBtn.disabled = true;

      var typing = document.createElement("div");
      typing.className = "au-msg bot";
      typing.textContent = "Searching & verifying AU Bank sources...";
      messagesEl.appendChild(typing);
      messagesEl.scrollTop = messagesEl.scrollHeight;

      fetch(apiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, session_id: sessionId, history: history }),
      })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          typing.remove();
          appendMessage("bot", formatBotText(data.answer || ""), data);
          renderChips(data.follow_ups || []);
          history.push({ role: "user", content: q });
          history.push({ role: "assistant", content: data.answer || "" });
          if (typeof options.onResponse === "function") options.onResponse(q, data);
        })
        .catch(function () {
          typing.remove();
          appendMessage("bot", "Unable to reach the search service right now. Please try again.");
        })
        .finally(function () {
          sendBtn.disabled = false;
        });
    }

    launcher.onclick = function () {
      panel.classList.toggle("open");
      if (!panel.classList.contains("open")) setSpotlight(false);
      else inputEl.focus();
    };
    closeBtn.onclick = function () {
      panel.classList.remove("open");
      setSpotlight(false);
    };
    backdrop.onclick = function () {
      panel.classList.remove("open");
      setSpotlight(false);
    };
    modeBtn.onclick = function () {
      setSpotlight(!panel.classList.contains("spotlight"));
    };
    sendBtn.onclick = function () { submitQuery(); };
    inputEl.addEventListener("keydown", function (e) {
      if (e.key === "Enter") submitQuery();
    });
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSpotlight(true);
      } else if (e.key === "Escape" && panel.classList.contains("spotlight")) {
        setSpotlight(false);
        panel.classList.remove("open");
      }
    });

    micBtn.onclick = function () {
      var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        appendMessage("bot", "Voice input is supported in Chrome/Edge browsers with microphone access.");
        return;
      }
      var rec = new SR();
      rec.lang = "en-IN";
      micBtn.textContent = "⏺";
      rec.onresult = function (ev) {
        var transcript = ev.results[0][0].transcript;
        inputEl.value = transcript;
        submitQuery(transcript);
      };
      rec.onend = function () { micBtn.textContent = "🎤"; };
      rec.start();
    };

    return {
      open: function () { panel.classList.add("open"); inputEl.focus(); },
      openSpotlight: function () { setSpotlight(true); },
      close: function () { panel.classList.remove("open"); setSpotlight(false); },
      ask: function (q) { panel.classList.add("open"); submitQuery(q); },
    };
  }

  return { init: createWidgetInstance };
});
