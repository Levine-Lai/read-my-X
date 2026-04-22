import csv
import json
import re
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "following_classified.csv"
HTML_PATH = ROOT / "following_board.html"


DEFAULT_FOLDERS = [
    {"id": "ai_circle", "label": "AI圈", "accent": "#ef5b38", "custom": False},
    {"id": "team_official", "label": "球队官方", "accent": "#0f8c7a", "custom": False},
    {"id": "sports_journalist", "label": "体育记者", "accent": "#2563eb", "custom": False},
    {"id": "fpl", "label": "FPL", "accent": "#7c3aed", "custom": False},
    {"id": "nba", "label": "NBA", "accent": "#ea580c", "custom": False},
    {"id": "other", "label": "其他", "accent": "#64748b", "custom": False},
]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def token_set(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_+#@./-]+", text.lower()))


def contains_any(text: str, words: list[str]) -> bool:
    lower = text.lower()
    tokens = token_set(text)
    for word in words:
        item = word.lower()
        if " " in item:
            if item in lower:
                return True
        elif item in tokens:
            return True
    return False


def infer_folder(row: dict[str, str]) -> tuple[str, str]:
    display_name = row["display_name"]
    screen_name = row["screen_name"]
    bio = row["bio"]
    original_category = row["category"]
    text = f"{display_name} {screen_name} {bio}"

    if original_category == "AI / Tech" or contains_any(
        text,
        [
            "ai",
            "openai",
            "anthropic",
            "llm",
            "gpt",
            "agent",
            "agents",
            "workspace",
            "automation",
            "autopilot",
            "model",
        ],
    ):
        return "ai_circle", "命中 AI / agent / workspace 相关关键词"

    if contains_any(text, ["fpl", "fantasy premier league", "fantasy football"]):
        return "fpl", "命中 FPL / Fantasy Premier League 关键词"

    if contains_any(
        text,
        [
            "nba",
            "basketball",
            "raptors",
            "pacers",
            "thunder",
            "celtics",
            "lakers",
            "mavericks",
            "knicks",
            "nets",
            "grizzlies",
            "spurs",
            "warriors",
            "suns",
        ],
    ):
        return "nba", "命中 NBA / 篮球关键词"

    if contains_any(
        text,
        [
            "official account",
            "official",
            "football club",
            "academy",
            "uefa",
            "women",
            "club",
            "fc.",
            "the official account",
        ],
    ) or screen_name.lower().endswith("official"):
        return "team_official", "命中球队官方账号关键词"

    if contains_any(
        text,
        [
            "journalist",
            "writer",
            "correspondent",
            "reporter",
            "editor-in-chief",
            "editor",
            "commentator",
            "analyst",
            "host",
            "coverage",
            "the athletic",
            "sportsnet",
            "mirror",
            "the times",
            "daily echo",
            "talksport",
            "lead writer",
        ],
    ) and contains_any(
        text,
        [
            "football",
            "sports",
            "arsenal",
            "premier league",
            "manchester",
            "united",
            "city",
            "spur",
            "villa",
            "nufc",
            "nba",
            "basketball",
            "tottenham",
            "chelsea",
            "bournemouth",
        ],
    ):
        return "sports_journalist", "命中体育记者 / 分析师关键词"

    return "other", "未命中指定规则"


def load_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    enriched = []
    for idx, row in enumerate(rows, start=1):
        folder_id, reason = infer_folder(row)
        enriched.append(
            {
                "id": idx,
                "screen_name": row["screen_name"],
                "display_name": normalize(row["display_name"]) or row["screen_name"],
                "bio": normalize(row["bio"]),
                "original_category": row["category"],
                "original_subcategory": row["subcategory"],
                "current_folder": folder_id,
                "reason": reason,
                "profile_url": f"https://x.com/{row['screen_name']}",
            }
        )
    return enriched


def build_html(data: list[dict[str, str]]) -> str:
    template = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>X Following 文件夹整理板</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700;800&family=Noto+Serif+SC:wght@400;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #edf1f4;
      --panel: rgba(252, 252, 250, 0.92);
      --panel-strong: rgba(255, 255, 255, 0.98);
      --ink: #18212b;
      --muted: #5f6974;
      --line: rgba(24, 33, 43, 0.1);
      --shadow: 0 24px 80px rgba(22, 29, 37, 0.08);
      --radius: 28px;
      --card-radius: 18px;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      color: var(--ink);
      font-family: "Manrope", sans-serif;
      background:
        radial-gradient(circle at top left, rgba(37, 99, 235, 0.12), transparent 28%),
        radial-gradient(circle at bottom right, rgba(239, 91, 56, 0.12), transparent 24%),
        linear-gradient(180deg, #eff3f6 0%, #e8edf1 100%);
      min-height: 100vh;
    }

    body::before {
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(24, 33, 43, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(24, 33, 43, 0.03) 1px, transparent 1px);
      background-size: 28px 28px;
      opacity: 0.45;
      mask-image: linear-gradient(180deg, rgba(0,0,0,0.8), transparent);
    }

    .app {
      width: min(1680px, calc(100vw - 28px));
      margin: 14px auto;
      display: grid;
      grid-template-columns: 320px 1fr;
      gap: 18px;
      align-items: start;
    }

    .sidebar,
    .main {
      background: var(--panel);
      border: 1px solid rgba(24, 33, 43, 0.08);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      backdrop-filter: blur(18px);
    }

    .sidebar {
      position: sticky;
      top: 14px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      max-height: calc(100vh - 28px);
      overflow: auto;
    }

    .sidebar-top {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
    }

    .title-wrap h1 {
      margin: 0;
      font-size: 28px;
      line-height: 0.96;
      letter-spacing: -0.05em;
    }

    .title-wrap p {
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 13px;
    }

    .folder-tools {
      display: flex;
      gap: 10px;
      align-items: center;
      flex-wrap: wrap;
    }

    button {
      border: none;
      border-radius: 14px;
      font: inherit;
      font-size: 13px;
      font-weight: 800;
      cursor: pointer;
      transition: transform 150ms ease, box-shadow 150ms ease, background 150ms ease;
    }

    button:hover { transform: translateY(-1px); }
    button:active { transform: translateY(1px); }

    .primary-btn {
      padding: 12px 14px;
      background: #18212b;
      color: #f5f8fb;
      box-shadow: 0 14px 30px rgba(24, 33, 43, 0.14);
    }

    .ghost-btn {
      padding: 11px 13px;
      background: rgba(24, 33, 43, 0.06);
      color: var(--ink);
    }

    .folder-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .folder-item {
      position: relative;
      display: grid;
      grid-template-columns: 1fr auto auto;
      gap: 10px;
      align-items: center;
      padding: 14px;
      border-radius: 18px;
      background: rgba(255,255,255,0.7);
      border: 1px solid rgba(24, 33, 43, 0.08);
      cursor: pointer;
      transition: transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
    }

    .folder-item:hover {
      transform: translateY(-1px);
      box-shadow: 0 16px 32px rgba(24, 33, 43, 0.08);
    }

    .folder-item.active {
      border-color: var(--accent);
      box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 60%, transparent), 0 18px 34px rgba(24, 33, 43, 0.08);
      background: linear-gradient(135deg, rgba(255,255,255,0.98), rgba(255,255,255,0.82));
    }

    .folder-item.drop-target {
      transform: translateY(-2px) scale(1.01);
      box-shadow: inset 0 0 0 2px var(--accent), 0 22px 40px rgba(24, 33, 43, 0.1);
    }

    .folder-main {
      display: flex;
      align-items: center;
      gap: 12px;
      min-width: 0;
    }

    .folder-dot {
      width: 12px;
      height: 12px;
      border-radius: 999px;
      background: var(--accent);
      box-shadow: 0 0 0 6px color-mix(in srgb, var(--accent) 18%, transparent);
      flex: 0 0 12px;
    }

    .folder-name {
      font-size: 16px;
      font-weight: 800;
      letter-spacing: -0.02em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .folder-count {
      padding: 8px 10px;
      border-radius: 999px;
      background: rgba(24, 33, 43, 0.06);
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
    }

    .folder-remove {
      width: 34px;
      height: 34px;
      border-radius: 12px;
      display: grid;
      place-items: center;
      background: rgba(24, 33, 43, 0.05);
      color: var(--muted);
      border: 1px solid rgba(24, 33, 43, 0.08);
      font-size: 16px;
      line-height: 1;
      padding: 0;
      box-shadow: none;
    }

    .main {
      padding: 18px;
      min-height: calc(100vh - 28px);
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    .main-top {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 16px;
      align-items: center;
    }

    .folder-hero h2 {
      margin: 0;
      font-size: clamp(28px, 4vw, 48px);
      line-height: 0.94;
      letter-spacing: -0.05em;
    }

    .folder-hero p {
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 14px;
    }

    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      justify-content: flex-end;
    }

    .search-wrap {
      position: relative;
      min-width: min(380px, 100%);
      flex: 1 1 300px;
    }

    .search-wrap input {
      width: 100%;
      border: 1px solid rgba(24, 33, 43, 0.09);
      background: rgba(255,255,255,0.88);
      color: var(--ink);
      border-radius: 16px;
      padding: 14px 16px 14px 46px;
      font: inherit;
      font-size: 14px;
      outline: none;
      transition: border-color 150ms ease, box-shadow 150ms ease;
    }

    .search-wrap input:focus {
      border-color: rgba(37, 99, 235, 0.35);
      box-shadow: 0 0 0 5px rgba(37, 99, 235, 0.08);
    }

    .search-wrap svg {
      position: absolute;
      left: 16px;
      top: 50%;
      transform: translateY(-50%);
      width: 17px;
      height: 17px;
      opacity: 0.55;
    }

    .stat-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
    }

    .stat {
      padding: 12px 14px;
      border-radius: 18px;
      background: rgba(255,255,255,0.72);
      border: 1px solid rgba(24, 33, 43, 0.07);
      min-width: 140px;
    }

    .stat-label {
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .stat-value {
      margin-top: 6px;
      font-size: 28px;
      line-height: 1;
      font-weight: 800;
      letter-spacing: -0.05em;
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      align-items: start;
    }

    .empty {
      padding: 36px 20px;
      border-radius: 24px;
      border: 1px dashed rgba(24, 33, 43, 0.16);
      background: rgba(255,255,255,0.55);
      color: var(--muted);
      font-size: 14px;
      text-align: center;
    }

    .card {
      background: var(--panel-strong);
      border-radius: var(--card-radius);
      border: 1px solid rgba(24, 33, 43, 0.08);
      box-shadow: 0 18px 40px rgba(24, 33, 43, 0.08);
      overflow: hidden;
      transition: transform 150ms ease, box-shadow 150ms ease;
      cursor: grab;
    }

    .card:hover {
      transform: translateY(-2px);
      box-shadow: 0 24px 46px rgba(24, 33, 43, 0.11);
    }

    .card.dragging {
      opacity: 0.48;
      transform: rotate(1.5deg);
      cursor: grabbing;
    }

    .card-top {
      padding: 14px;
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
      align-items: start;
      cursor: pointer;
    }

    .card-title {
      margin: 0;
      font-size: 18px;
      line-height: 1.02;
      letter-spacing: -0.03em;
    }

    .card-handle {
      display: inline-block;
      margin-top: 4px;
      color: var(--muted);
      font-size: 13px;
    }

    .card-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      margin-top: 12px;
      padding: 8px 10px;
      border-radius: 999px;
      background: rgba(24, 33, 43, 0.06);
      color: var(--ink);
      font-size: 12px;
      font-weight: 800;
    }

    .card-chip::before {
      content: "";
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: var(--accent);
    }

    .toggle {
      width: 38px;
      height: 38px;
      display: grid;
      place-items: center;
      border-radius: 12px;
      padding: 0;
      background: rgba(24, 33, 43, 0.05);
      color: var(--ink);
      box-shadow: none;
    }

    .toggle svg {
      width: 18px;
      height: 18px;
      transition: transform 150ms ease;
    }

    .card.open .toggle svg { transform: rotate(180deg); }

    .card-detail {
      display: none;
      padding: 0 14px 14px;
      border-top: 1px solid rgba(24, 33, 43, 0.07);
      background: linear-gradient(180deg, rgba(24, 33, 43, 0.018), rgba(24, 33, 43, 0));
    }

    .card.open .card-detail { display: block; }

    .card-detail p {
      margin: 12px 0 0;
      font-size: 14px;
      line-height: 1.6;
      color: #33404d;
      font-family: "Noto Serif SC", serif;
      word-break: break-word;
    }

    .detail-grid {
      display: grid;
      gap: 8px;
      margin-top: 12px;
    }

    .detail-item {
      padding: 10px 12px;
      border-radius: 14px;
      background: rgba(255,255,255,0.8);
      border: 1px solid rgba(24, 33, 43, 0.07);
      font-size: 13px;
      color: #405060;
    }

    .detail-item strong {
      display: block;
      margin-bottom: 6px;
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .profile-link {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      margin-top: 12px;
      color: inherit;
      font-size: 13px;
      font-weight: 800;
      text-decoration: none;
    }

    .profile-link:hover { text-decoration: underline; }

    .footer-note {
      color: var(--muted);
      font-size: 12px;
      text-align: right;
    }

    @media (max-width: 1380px) {
      .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }

    @media (max-width: 1080px) {
      .app {
        grid-template-columns: 1fr;
      }

      .sidebar,
      .main {
        position: static;
        max-height: none;
      }

      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }

      .main-top {
        grid-template-columns: 1fr;
      }
    }

    @media (max-width: 680px) {
      .app { width: min(100vw - 16px, 1680px); margin: 8px auto; }
      .grid { grid-template-columns: 1fr; }
      .actions { justify-content: stretch; }
      .search-wrap { min-width: 100%; }
    }
  </style>
</head>
<body>
  <div class="app">
    <aside class="sidebar">
      <div class="sidebar-top">
        <div class="title-wrap">
          <h1>Following Folders</h1>
          <p id="folderSummary">0 folders</p>
        </div>
        <button id="addFolderBtn" class="primary-btn" type="button">新增文件夹</button>
      </div>
      <div id="folderList" class="folder-list"></div>
    </aside>

    <section class="main">
      <div class="main-top">
        <div class="folder-hero">
          <h2 id="activeFolderName">文件夹</h2>
          <p id="activeFolderMeta">0 people</p>
        </div>
        <div class="actions">
          <label class="search-wrap">
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M10.5 18a7.5 7.5 0 1 1 5.3-2.2L21 21" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
            <input id="searchInput" type="search" placeholder="搜索姓名 / @用户名 / bio" />
          </label>
          <button id="exportFolderBtn" class="primary-btn" type="button">导出当前文件夹 CSV</button>
          <button id="resetBtn" class="ghost-btn" type="button">重置</button>
        </div>
      </div>

      <div class="stat-bar">
        <div class="stat">
          <div class="stat-label">总人数</div>
          <div id="totalCount" class="stat-value">0</div>
        </div>
        <div class="stat">
          <div class="stat-label">当前文件夹</div>
          <div id="folderCount" class="stat-value">0</div>
        </div>
        <div class="stat">
          <div class="stat-label">搜索结果</div>
          <div id="visibleCount" class="stat-value">0</div>
        </div>
      </div>

      <div id="cardGrid" class="grid"></div>
      <div class="footer-note">生成时间：__GENERATED__</div>
    </section>
  </div>

  <script>
    const DEFAULT_FOLDERS = __FOLDERS__;
    const INITIAL_USERS = __DATA__;
    const STORAGE_KEY = "following-folder-board-v2";

    let draggedId = null;
    let filterQuery = "";
    let folders = [];
    let users = [];
    let activeFolderId = DEFAULT_FOLDERS[0].id;

    boot();

    function boot() {
      hydrateState();
      bindEvents();
      render();
    }

    function bindEvents() {
      document.getElementById("searchInput").addEventListener("input", (event) => {
        filterQuery = event.target.value.trim().toLowerCase();
        renderCards();
      });

      document.getElementById("addFolderBtn").addEventListener("click", addFolder);
      document.getElementById("exportFolderBtn").addEventListener("click", exportCurrentFolder);
      document.getElementById("resetBtn").addEventListener("click", resetAll);
    }

    function hydrateState() {
      const saved = loadState();
      const savedFolders = saved?.folders || [];
      const defaultMap = new Map(DEFAULT_FOLDERS.map((folder) => [folder.id, folder]));
      folders = [
        ...DEFAULT_FOLDERS.map((folder) => ({ ...folder })),
        ...savedFolders
          .filter((folder) => !defaultMap.has(folder.id))
          .map((folder) => ({ ...folder, custom: true })),
      ];

      const orderMap = new Map((saved?.order || []).map((screenName, index) => [screenName, index]));
      const folderMap = new Map(Object.entries(saved?.assignments || {}));
      users = INITIAL_USERS.map((user, index) => ({
        ...user,
        current_folder: folderMap.get(user.screen_name) || user.current_folder,
        orderIndex: orderMap.has(user.screen_name) ? orderMap.get(user.screen_name) : index,
      })).sort((a, b) => a.orderIndex - b.orderIndex);

      const validFolderIds = new Set(folders.map((folder) => folder.id));
      users.forEach((user) => {
        if (!validFolderIds.has(user.current_folder)) {
          user.current_folder = "other";
        }
      });

      activeFolderId = validFolderIds.has(saved?.activeFolderId) ? saved.activeFolderId : DEFAULT_FOLDERS[0].id;
    }

    function loadState() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch (error) {
        console.warn("state load failed", error);
        return null;
      }
    }

    function saveState() {
      const payload = {
        folders: folders.filter((folder) => folder.custom),
        assignments: Object.fromEntries(users.map((user) => [user.screen_name, user.current_folder])),
        order: users.map((user) => user.screen_name),
        activeFolderId,
      };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    }

    function resetAll() {
      localStorage.removeItem(STORAGE_KEY);
      filterQuery = "";
      document.getElementById("searchInput").value = "";
      hydrateState();
      render();
    }

    function getFolderById(folderId) {
      return folders.find((folder) => folder.id === folderId);
    }

    function folderUsers(folderId) {
      return users.filter((user) => user.current_folder === folderId);
    }

    function visibleUsersInFolder(folderId) {
      const q = filterQuery;
      const scoped = folderUsers(folderId);
      if (!q) return scoped;
      return scoped.filter((user) => {
        const haystack = [
          user.display_name,
          user.screen_name,
          user.bio,
          user.original_category,
          user.original_subcategory,
          user.reason,
        ].join(" ").toLowerCase();
        return haystack.includes(q);
      });
    }

    function render() {
      renderFolders();
      renderCards();
      updateStats();
    }

    function renderFolders() {
      const folderList = document.getElementById("folderList");
      folderList.innerHTML = "";

      folders.forEach((folder) => {
        const item = document.createElement("div");
        item.className = "folder-item" + (folder.id === activeFolderId ? " active" : "");
        item.style.setProperty("--accent", folder.accent);
        item.dataset.folderId = folder.id;

        item.addEventListener("click", () => {
          activeFolderId = folder.id;
          saveState();
          render();
        });

        item.addEventListener("dragover", (event) => {
          event.preventDefault();
          item.classList.add("drop-target");
        });

        item.addEventListener("dragleave", () => item.classList.remove("drop-target"));

        item.addEventListener("drop", (event) => {
          event.preventDefault();
          item.classList.remove("drop-target");
          if (!draggedId) return;
          moveUserToFolder(draggedId, folder.id);
        });

        const count = folderUsers(folder.id).length;
        const removeButton = folder.custom
          ? `<button class="folder-remove" type="button" aria-label="删除文件夹" data-remove-folder="${folder.id}">×</button>`
          : `<span></span>`;

        item.innerHTML = `
          <div class="folder-main">
            <span class="folder-dot"></span>
            <span class="folder-name">${escapeHtml(folder.label)}</span>
          </div>
          <span class="folder-count">${count}</span>
          ${removeButton}
        `;

        const remove = item.querySelector("[data-remove-folder]");
        if (remove) {
          remove.addEventListener("click", (event) => {
            event.stopPropagation();
            removeFolder(folder.id);
          });
        }

        folderList.appendChild(item);
      });

      document.getElementById("folderSummary").textContent = `${folders.length} folders`;
    }

    function renderCards() {
      const activeFolder = getFolderById(activeFolderId) || folders[0];
      const cardGrid = document.getElementById("cardGrid");
      const list = visibleUsersInFolder(activeFolder.id);

      document.getElementById("activeFolderName").textContent = activeFolder.label;
      document.getElementById("activeFolderMeta").textContent = `${folderUsers(activeFolder.id).length} 人`;
      cardGrid.innerHTML = "";

      if (!list.length) {
        const empty = document.createElement("div");
        empty.className = "empty";
        empty.textContent = filterQuery ? "这个文件夹里没有匹配当前搜索的卡片。" : "这个文件夹目前是空的，把左边别的卡片拖进来。";
        cardGrid.appendChild(empty);
        updateStats();
        return;
      }

      list.forEach((user) => cardGrid.appendChild(createCard(user, activeFolder)));
      updateStats();
    }

    function updateStats() {
      const currentUsers = folderUsers(activeFolderId);
      const visibleUsers = visibleUsersInFolder(activeFolderId);
      document.getElementById("totalCount").textContent = String(users.length);
      document.getElementById("folderCount").textContent = String(currentUsers.length);
      document.getElementById("visibleCount").textContent = String(visibleUsers.length);
    }

    function createCard(user, folder) {
      const card = document.createElement("article");
      card.className = "card";
      card.draggable = true;
      card.dataset.screenName = user.screen_name;
      card.style.setProperty("--accent", folder.accent);

      card.addEventListener("dragstart", () => {
        draggedId = user.screen_name;
        card.classList.add("dragging");
      });

      card.addEventListener("dragend", () => {
        draggedId = null;
        card.classList.remove("dragging");
      });

      const bio = user.bio || "暂无 bio";
      const original = `${user.original_category} / ${user.original_subcategory}`;
      card.innerHTML = `
        <div class="card-top">
          <div>
            <h3 class="card-title">${escapeHtml(user.display_name)}</h3>
            <span class="card-handle">@${escapeHtml(user.screen_name)}</span>
            <span class="card-chip">${escapeHtml(folder.label)}</span>
          </div>
          <button class="toggle" type="button" aria-label="展开详情">
            <svg viewBox="0 0 24 24" fill="none"><path d="M6 9.5 12 15l6-5.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </button>
        </div>
        <div class="card-detail">
          <p>${escapeHtml(bio)}</p>
          <div class="detail-grid">
            <div class="detail-item">
              <strong>原始分类</strong>
              ${escapeHtml(original)}
            </div>
            <div class="detail-item">
              <strong>命中理由</strong>
              ${escapeHtml(user.reason)}
            </div>
          </div>
          <a class="profile-link" href="${user.profile_url}" target="_blank" rel="noreferrer">打开 X 主页</a>
        </div>
      `;

      const toggle = () => card.classList.toggle("open");
      card.querySelector(".toggle").addEventListener("click", (event) => {
        event.stopPropagation();
        toggle();
      });
      card.querySelector(".card-top").addEventListener("click", toggle);
      return card;
    }

    function moveUserToFolder(screenName, folderId) {
      const index = users.findIndex((user) => user.screen_name === screenName);
      if (index === -1) return;
      const [moved] = users.splice(index, 1);
      moved.current_folder = folderId;
      users.push(moved);
      activeFolderId = folderId;
      saveState();
      render();
    }

    function addFolder() {
      const raw = window.prompt("新文件夹名称");
      const label = (raw || "").trim();
      if (!label) return;

      const existing = new Set(folders.map((folder) => folder.label.toLowerCase()));
      if (existing.has(label.toLowerCase())) {
        window.alert("这个文件夹已经存在。");
        return;
      }

      const id = `custom_${Date.now()}`;
      const accentPool = ["#e11d48", "#f97316", "#14b8a6", "#8b5cf6", "#0ea5e9", "#22c55e"];
      const folder = {
        id,
        label,
        accent: accentPool[folders.length % accentPool.length],
        custom: true,
      };
      folders.push(folder);
      activeFolderId = id;
      saveState();
      render();
    }

    function removeFolder(folderId) {
      const folder = getFolderById(folderId);
      if (!folder || !folder.custom) return;
      const ok = window.confirm(`删除文件夹“${folder.label}”？其中卡片会移动到“其他”。`);
      if (!ok) return;

      users.forEach((user) => {
        if (user.current_folder === folderId) {
          user.current_folder = "other";
        }
      });
      folders = folders.filter((item) => item.id !== folderId);
      if (activeFolderId === folderId) {
        activeFolderId = "other";
      }
      saveState();
      render();
    }

    function exportCurrentFolder() {
      const folder = getFolderById(activeFolderId);
      const list = folderUsers(activeFolderId);
      const rows = [
        [
          "screen_name",
          "display_name",
          "bio",
          "folder_id",
          "folder_label",
          "original_category",
          "original_subcategory",
        ].join(","),
      ];

      list.forEach((user) => {
        rows.push([
          user.screen_name,
          user.display_name,
          user.bio,
          user.current_folder,
          folder.label,
          user.original_category,
          user.original_subcategory,
        ].map(csvEscape).join(","));
      });

      const blob = new Blob(["\uFEFF" + rows.join("\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${sanitizeFilename(folder.label)}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    }

    function sanitizeFilename(value) {
      return String(value).replace(/[\\/:*?"<>|]+/g, "_").trim() || "folder";
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }

    function csvEscape(value) {
      const text = String(value ?? "");
      if (/[",\n]/.test(text)) {
        return `"${text.replaceAll('"', '""')}"`;
      }
      return text;
    }
  </script>
</body>
</html>
"""
    html = template.replace("__FOLDERS__", json.dumps(DEFAULT_FOLDERS, ensure_ascii=False))
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    html = html.replace("__GENERATED__", datetime.now().strftime("%Y-%m-%d %H:%M"))
    return html


def main() -> None:
    rows = load_rows()
    html = build_html(rows)
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"saved {HTML_PATH}")


if __name__ == "__main__":
    main()
