import "./style.css";

const viewportEl = document.getElementById("messages-viewport");
const messagesEl = document.getElementById("messages");
const formEl = document.getElementById("chat-form");
const inputEl = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const newChatBtn = document.getElementById("new-chat-btn");
const quickListEl = document.getElementById("quick-list");
const statusCardEl = document.getElementById("status-card");
const statusTitleEl = document.getElementById("status-title");
const statusSubEl = document.getElementById("status-sub");
const themeBtn = document.getElementById("theme-btn");
const moonIcon = document.getElementById("theme-icon-moon");
const sunIcon = document.getElementById("theme-icon-sun");

const BOT_AVATAR_SVG = `
  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" />
  </svg>
`;

const LINK_ICON_SVG = `
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" />
    <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
  </svg>
`;

const EXTERNAL_ICON_SVG = `
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
    <polyline points="15 3 21 3 21 9" />
    <line x1="10" y1="14" x2="21" y2="3" />
  </svg>
`;

const COPY_ICON_SVG = `
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
  </svg>
`;

const CHECK_ICON_SVG = `
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <polyline points="20 6 9 17 4 12" />
  </svg>
`;

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatInline(text) {
  let html = escapeHtml(text);
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
  );
  html = html.replace(
    /(^|[\s(])(https?:\/\/[^\s<)]+)/g,
    '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>'
  );
  return html;
}

function parseReply(rawText) {
  const lines = rawText.split(/\r?\n/);
  const citations = [];
  const bodyLines = [];

  for (const line of lines) {
    const trimmed = line.trim();
    const citeMatch = trimmed.match(/^(?:[-•*]\s*)?Article URL:\s*(https?:\/\/\S+)/i);
    if (citeMatch) {
      const cleanUrl = citeMatch[1].replace(/[.,;)]+$/, "");
      if (!citations.includes(cleanUrl)) {
        citations.push(cleanUrl);
      }
      continue;
    }
    bodyLines.push(line);
  }

  let htmlParts = [];
  let inList = false;

  for (const line of bodyLines) {
    const trimmed = line.trim();
    if (!trimmed) {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      continue;
    }

    const bulletMatch = trimmed.match(/^(?:[-•*]|\d+\.)\s+(.*)$/);
    if (bulletMatch) {
      if (!inList) {
        htmlParts.push("<ul>");
        inList = true;
      }
      htmlParts.push(`<li>${formatInline(bulletMatch[1])}</li>`);
    } else {
      if (inList) {
        htmlParts.push("</ul>");
        inList = false;
      }
      htmlParts.push(`<p>${formatInline(trimmed)}</p>`);
    }
  }

  if (inList) {
    htmlParts.push("</ul>");
  }

  return {
    bodyHtml: htmlParts.join("") || `<p>${formatInline(rawText)}</p>`,
    citations,
  };
}

function scrollToBottom() {
  viewportEl.scrollTop = viewportEl.scrollHeight;
}

function renderWelcome() {
  messagesEl.innerHTML = `
    <div class="welcome-card">
      <div class="welcome-badge">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" />
        </svg>
        <span>OptiSigns Knowledge Base</span>
      </div>
      <h3>How can I help you today?</h3>
      <p>
        Ask any question about OptiSigns setup, apps, or screens. Every reply is
        grounded in synced Help Center documentation with direct article citations.
      </p>
      <div class="welcome-chips">
        <button class="welcome-chip" type="button" data-q="How do I add a YouTube video?">
          How do I add a YouTube video?
        </button>
        <button class="welcome-chip" type="button" data-q="How do I use the YouTube Playlist app?">
          YouTube Playlist setup
        </button>
        <button class="welcome-chip" type="button" data-q="How do I show subtitles on a YouTube video?">
          Enable YouTube subtitles
        </button>
      </div>
    </div>
  `;
}

function clearWelcomeIfPresent() {
  const welcome = messagesEl.querySelector(".welcome-card");
  if (welcome) welcome.remove();
}

function appendUserMessage(text) {
  clearWelcomeIfPresent();
  const row = document.createElement("div");
  row.className = "msg-row user";
  row.innerHTML = `<div class="msg-bubble">${escapeHtml(text)}</div>`;
  messagesEl.appendChild(row);
  scrollToBottom();
}

function appendLoadingMessage() {
  const row = document.createElement("div");
  row.className = "msg-row bot";
  row.innerHTML = `
    <div class="msg-avatar" aria-hidden="true">${BOT_AVATAR_SVG}</div>
    <div class="msg-bubble">
      <div class="typing-indicator" aria-label="Searching knowledge base">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-label">Searching documentation...</span>
      </div>
    </div>
  `;
  messagesEl.appendChild(row);
  scrollToBottom();
  return row;
}

function renderBotReply(row, rawText, isError = false) {
  const bubble = row.querySelector(".msg-bubble");
  if (isError) {
    bubble.classList.add("error");
    bubble.textContent = rawText;
    return;
  }

  const { bodyHtml, citations } = parseReply(rawText);

  const citationsHtml = citations.length
    ? `
      <div class="citations">
        <div class="citations-title">Article URL Citations (${citations.length})</div>
        <div class="citation-list">
          ${citations
            .map(
              (url) => `
              <a class="citation-card" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">
                ${LINK_ICON_SVG}
                <span class="citation-url">${escapeHtml(url)}</span>
                ${EXTERNAL_ICON_SVG}
              </a>
            `
            )
            .join("")}
        </div>
      </div>
    `
    : "";

  bubble.innerHTML = `
    <div class="msg-body">${bodyHtml}</div>
    ${citationsHtml}
    <div class="msg-actions">
      <button class="copy-btn" type="button" aria-label="Copy response">
        ${COPY_ICON_SVG}
        <span>Copy</span>
      </button>
    </div>
  `;

  const copyBtn = bubble.querySelector(".copy-btn");
  copyBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(rawText);
      copyBtn.innerHTML = `${CHECK_ICON_SVG}<span>Copied</span>`;
      setTimeout(() => {
        copyBtn.innerHTML = `${COPY_ICON_SVG}<span>Copy</span>`;
      }, 1800);
    } catch {
      // Clipboard unavailable
    }
  });

  scrollToBottom();
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (data.ok) {
      statusCardEl.classList.remove("error");
      statusCardEl.classList.add("ready");
      statusTitleEl.textContent = "Knowledge Base Ready";
      statusSubEl.textContent = data.model;
    } else {
      statusCardEl.classList.add("error");
      statusTitleEl.textContent = "Connection Error";
      statusSubEl.textContent = data.error || "Check .env config";
    }
  } catch {
    statusCardEl.classList.add("error");
    statusTitleEl.textContent = "API Offline";
    statusSubEl.textContent = "Start server on port 3001";
  }
}

async function sendQuestion(question) {
  const text = question.trim();
  if (!text || sendBtn.disabled) return;

  appendUserMessage(text);
  inputEl.value = "";
  inputEl.disabled = true;
  sendBtn.disabled = true;

  const botRow = appendLoadingMessage();

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json();

    if (!res.ok) {
      renderBotReply(botRow, data.error || "Failed to retrieve an answer.", true);
    } else {
      renderBotReply(botRow, data.reply, false);
    }
  } catch (err) {
    renderBotReply(botRow, `Network error: ${err.message}`, true);
  } finally {
    inputEl.disabled = false;
    sendBtn.disabled = false;
    inputEl.focus();
  }
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const isDark = theme === "dark";
  moonIcon.classList.toggle("hidden", isDark);
  sunIcon.classList.toggle("hidden", !isDark);
  localStorage.setItem("optibot-theme", theme);
}

themeBtn.addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
});

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  sendQuestion(inputEl.value);
});

quickListEl.addEventListener("click", (e) => {
  const btn = e.target.closest(".quick-btn");
  if (btn) sendQuestion(btn.dataset.q);
});

messagesEl.addEventListener("click", (e) => {
  const chip = e.target.closest(".welcome-chip");
  if (chip) sendQuestion(chip.dataset.q);
});

newChatBtn.addEventListener("click", () => {
  renderWelcome();
  inputEl.focus();
});

applyTheme(localStorage.getItem("optibot-theme") || "light");
renderWelcome();
checkHealth();
