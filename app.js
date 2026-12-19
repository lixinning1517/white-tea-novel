(function () {
  const STORAGE_THEME = "wt_theme";
  const STORAGE_FONT = "wt_font";
  const STORAGE_SIZE = "wt_size";
  const STORAGE_LAST_CH = "wt_last_chapter";

  let manifest = null;
  let currentChapter = null;
  let sortAsc = true;

  const $ = (id) => document.getElementById(id);

  // 初始化阅读偏好
  function initPrefs() {
    const theme = localStorage.getItem(STORAGE_THEME) || "paper";
    const font = localStorage.getItem(STORAGE_FONT) || "serif";
    const size = parseInt(localStorage.getItem(STORAGE_SIZE) || "18", 10);
    applyTheme(theme);
    applyFont(font);
    applySize(size);
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(STORAGE_THEME, theme);
    document.querySelectorAll("[data-theme-set]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.themeSet === theme);
    });
  }

  function applyFont(font) {
    document.documentElement.setAttribute("data-font", font);
    localStorage.setItem(STORAGE_FONT, font);
    document.querySelectorAll("[data-font-set]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.fontSet === font);
    });
  }

  function applySize(size) {
    const clamped = Math.max(14, Math.min(24, size));
    document.documentElement.style.setProperty("--reader-size", clamped + "px");
    $("fontSizeVal").textContent = clamped + "px";
    localStorage.setItem(STORAGE_SIZE, String(clamped));
  }

  function formatChars(n) {
    if (n >= 10000) return (n / 10000).toFixed(1) + " 万字";
    return n.toLocaleString("zh-CN") + " 字";
  }

  // 加载目录清单
  async function loadManifest() {
    try {
      const res = await fetch("data/manifest.json?t=" + Date.now());
      if (!res.ok) throw new Error("manifest not found");
      manifest = await res.json();
      renderHome();
      handleRoute();
    } catch (e) {
      $("catalogContainer").innerHTML =
        '<div class="loading-text">未找到目录数据，请先运行 <code>python3 scripts/build_index.py</code> 或通过本地服务器/GitHub Pages 打开。</div>';
    }
  }

  function renderHome() {
    $("bookTitle").textContent = manifest.bookTitle;
    $("bookSubtitle").textContent = manifest.subtitle;
    $("bookTagline").textContent = manifest.tagline;
    $("statChapters").textContent = `${manifest.storyChaptersCount} 章`;
    $("statChars").textContent = formatChars(manifest.totalChars);
    $("statUpdated").textContent = manifest.updatedAt;

    const pct = Math.min(100, (manifest.storyChaptersCount / manifest.targetChapters) * 100);
    $("progressFill").style.width = pct.toFixed(1) + "%";

    const lastCh = localStorage.getItem(STORAGE_LAST_CH);
    const continueBtn = $("continueReadBtn");
    if (lastCh && manifest.chapters.some((c) => String(c.num) === String(lastCh))) {
      const found = manifest.chapters.find((c) => String(c.num) === String(lastCh));
      continueBtn.style.display = "inline-block";
      continueBtn.textContent = `继续阅读：${found.fullTitle}`;
      continueBtn.onclick = () => openChapter(found.num);
    } else {
      continueBtn.style.display = "none";
    }

    $("startReadBtn").onclick = () => {
      const firstStory = manifest.chapters.find((c) => c.num >= 92) || manifest.chapters[0];
      if (firstStory) openChapter(firstStory.num);
    };

    renderCatalog();
    renderDrawer();
  }

  function renderCatalog() {
    const q = ($("searchInput").value || "").trim().toLowerCase();
    let list = manifest.chapters.filter((ch) => {
      if (!q) return true;
      return ch.fullTitle.toLowerCase().includes(q) || String(ch.num).includes(q);
    });
    if (!sortAsc) list = [...list].reverse();

    if (!list.length) {
      $("catalogContainer").innerHTML = '<div class="loading-text">没有匹配的章节</div>';
      return;
    }

    // 按卷分组
    const groups = new Map();
    for (const ch of list) {
      const key = ch.volumeId;
      if (!groups.has(key)) {
        groups.set(key, { name: ch.volumeName, range: ch.volumeRange, items: [] });
      }
      groups.get(key).items.push(ch);
    }

    const container = $("catalogContainer");
    container.innerHTML = "";
    for (const [, group] of groups) {
      const block = document.createElement("div");
      block.className = "volume-block";

      const header = document.createElement("div");
      header.className = "volume-header";
      header.innerHTML = `<span>${group.name}</span><span class="volume-range">${group.range}</span>`;
      block.appendChild(header);

      const grid = document.createElement("div");
      grid.className = "chapter-grid";
      for (const ch of group.items) {
        const card = document.createElement("button");
        card.className = "chapter-card";
        card.innerHTML = `
          <span class="chapter-card-title">${ch.fullTitle}</span>
          <span class="chapter-card-meta">${ch.chars.toLocaleString("zh-CN")} 字</span>
        `;
        card.onclick = () => openChapter(ch.num);
        grid.appendChild(card);
      }
      block.appendChild(grid);
      container.appendChild(block);
    }
  }

  function renderDrawer() {
    const drawerList = $("drawerList");
    drawerList.innerHTML = "";
    for (const ch of manifest.chapters) {
      const btn = document.createElement("button");
      btn.className = "drawer-item";
      btn.dataset.chNum = ch.num;
      btn.textContent = ch.fullTitle;
      btn.onclick = () => {
        closeDrawer();
        openChapter(ch.num);
      };
      drawerList.appendChild(btn);
    }
  }

  function openChapter(num) {
    window.location.hash = `#ch-${num}`;
  }

  function showHome() {
    window.location.hash = "";
  }

  async function renderChapterView(num) {
    const item = manifest.chapters.find((c) => c.num === num);
    if (!item) {
      showHome();
      return;
    }

    $("homeView").style.display = "none";
    $("readerView").style.display = "block";
    $("tocToggleBtn").style.display = "inline-block";
    $("readerTitle").textContent = "加载中…";
    $("readerBody").innerHTML = "";

    try {
      const res = await fetch(item.file + "?t=" + Date.now());
      const data = await res.json();
      currentChapter = data;
      localStorage.setItem(STORAGE_LAST_CH, String(data.num));

      $("topbarTitle").textContent = data.fullTitle;
      $("readerMeta").textContent = `${data.volume.name} · ${data.chars.toLocaleString("zh-CN")} 字`;
      $("readerTitle").textContent = data.fullTitle;
      document.title = `${data.fullTitle} - ${manifest.bookTitle}`;

      const frag = document.createDocumentFragment();
      for (const para of data.paragraphs) {
        const p = document.createElement("p");
        p.textContent = para;
        frag.appendChild(p);
      }
      $("readerBody").innerHTML = "";
      $("readerBody").appendChild(frag);

      $("prevBtn").disabled = data.prev === null;
      $("prevBtn").onclick = () => data.prev !== null && openChapter(data.prev);
      $("nextBtn").disabled = data.next === null;
      $("nextBtn").onclick = () => data.next !== null && openChapter(data.next);

      document.querySelectorAll(".drawer-item").forEach((el) => {
        el.classList.toggle("active", Number(el.dataset.chNum) === data.num);
      });

      window.scrollTo({ top: 0, behavior: "instant" });
    } catch (e) {
      $("readerTitle").textContent = "章节加载失败";
    }
  }

  function renderHomeView() {
    currentChapter = null;
    $("readerView").style.display = "none";
    $("homeView").style.display = "block";
    $("tocToggleBtn").style.display = "none";
    $("topbarTitle").textContent = "";
    if (manifest) {
      document.title = `${manifest.bookTitle} · 许霜线连载`;
      renderHome();
    }
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function handleRoute() {
    const match = window.location.hash.match(/^#ch-(\d+)$/);
    if (match) {
      renderChapterView(parseInt(match[1], 10));
    } else {
      renderHomeView();
    }
  }

  function openDrawer() {
    $("drawerBackdrop").classList.add("open");
    $("tocDrawer").classList.add("open");
  }

  function closeDrawer() {
    $("drawerBackdrop").classList.remove("open");
    $("tocDrawer").classList.remove("open");
  }

  // 事件绑定
  window.addEventListener("hashchange", handleRoute);
  $("homeBtn").onclick = showHome;
  $("backCatalogBtn").onclick = showHome;
  $("tocToggleBtn").onclick = openDrawer;
  $("drawerCloseBtn").onclick = closeDrawer;
  $("drawerBackdrop").onclick = closeDrawer;

  $("settingsToggleBtn").onclick = (e) => {
    e.stopPropagation();
    $("settingsPopover").classList.toggle("open");
  };
  document.addEventListener("click", (e) => {
    if (!$("settingsPopover").contains(e.target) && e.target !== $("settingsToggleBtn")) {
      $("settingsPopover").classList.remove("open");
    }
  });

  document.querySelectorAll("[data-theme-set]").forEach((btn) => {
    btn.onclick = () => applyTheme(btn.dataset.themeSet);
  });
  document.querySelectorAll("[data-font-set]").forEach((btn) => {
    btn.onclick = () => applyFont(btn.dataset.fontSet);
  });
  $("fontDecBtn").onclick = () => {
    const cur = parseInt(localStorage.getItem(STORAGE_SIZE) || "18", 10);
    applySize(cur - 1);
  };
  $("fontIncBtn").onclick = () => {
    const cur = parseInt(localStorage.getItem(STORAGE_SIZE) || "18", 10);
    applySize(cur + 1);
  };

  $("searchInput").addEventListener("input", () => manifest && renderCatalog());
  $("sortBtn").onclick = () => {
    sortAsc = !sortAsc;
    $("sortBtn").textContent = sortAsc ? "正序 ↓" : "倒序 ↑";
    if (manifest) renderCatalog();
  };

  // 键盘左右翻页
  document.addEventListener("keydown", (e) => {
    if (!currentChapter) return;
    if (e.key === "ArrowLeft" && currentChapter.prev !== null) openChapter(currentChapter.prev);
    if (e.key === "ArrowRight" && currentChapter.next !== null) openChapter(currentChapter.next);
  });

  initPrefs();
  loadManifest();
})();
