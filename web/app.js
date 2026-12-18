(() => {
  const DAYS_ID = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
  const MONTHS_ID = [
    'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
  ];

  const MOODS = [
    '🔥 Locked In',
    '☕ Chill Mode',
    '🎧 Deep Work',
    '✨ Creative Flow',
    '🌿 Slow & Steady',
    '🌙 Late Night Vibe',
  ];

  const EFFECTS = [
    { id: 'sunbeams', label: '🌿 Sunbeams' },
    { id: 'mist', label: '🌫️ Mist' },
    { id: 'leaves', label: '🍃 Leaves' },
    { id: 'fireflies', label: '✨ Fireflies' },
    { id: 'rain', label: '🌧️ Rain' },
    { id: 'snow', label: '❄️ Snow' },
    { id: 'petals', label: '🌸 Petals' },
    { id: 'aurora', label: '🌌 Aurora' },
    { id: 'clean', label: '⚡ Clean' },
  ];

  const WP_MODES = [
    { id: 'nature', label: '🌿 NATURE' },
    { id: 'bing', label: '🌍 DAILY' },
    { id: 'all', label: '✨ ALL' },
  ];

  const RADIO_STATIONS = [
    { id: 'delta',    name: 'Delta FM',        freq: '99.1 FM',  tag: 'Lagu Enak & Santai',    url: 'https://stream.rcs.revma.com/k02rmq48kxcwv' },
    { id: 'female',   name: 'FeMale Radio',    freq: '97.9 FM',  tag: 'Love, Life & Music',    url: 'https://stream.rcs.revma.com/9thenqqd2ncwv' },
    { id: 'prambors', name: 'Prambors FM',     freq: '102.2 FM', tag: 'Gen-Z Hits & Pop',      url: 'https://stream.rcs.revma.com/h77wwp48kxcwv' },
    { id: 'hardrock', name: 'Hard Rock FM',    freq: '87.6 FM',  tag: 'Lifestyle & Hits',      url: 'https://n06.radiojar.com/7csmg90fuqruv' },
    { id: 'genfm',    name: 'Gen FM',          freq: '98.7 FM',  tag: 'Suara Musik Terkini',   url: 'https://ic2.mari.co.id:8443/genfm' },
    { id: 'jakfm',    name: 'Jak FM',          freq: '101.0 FM', tag: 'Musik Terbaik Jakarta', url: 'https://ic2.mari.co.id:8443/jakfm' },
    { id: 'iradio',   name: 'I-Radio Jakarta', freq: '89.6 FM',  tag: '100% Musik Indonesia',  url: 'https://stream.radiojar.com/4ywdgup3bnzuv' },
    { id: 'kisfm',    name: 'KIS FM',          freq: '95.1 FM',  tag: 'Top 40 & Upbeat',       url: 'https://stream.radiokis.id/kisfm2' },
    { id: 'mustang',  name: 'Mustang FM',      freq: '88.0 FM',  tag: 'All-Time Hits',         url: 'https://ic2.mari.co.id:8443/mustangfm' },
    { id: 'elshinta', name: 'Radio Elshinta',  freq: '90.0 FM',  tag: 'News & Talk Indonesia', url: 'https://stream-ssl.arenastreaming.com:8000/jakarta' },
  ];

  const NOTE_COLORS = [
    { id: 'butter', hex: '#fde8a5' },
    { id: 'matcha', hex: '#bae7c9' },
    { id: 'blush', hex: '#fdc6da' },
    { id: 'sky', hex: '#b8e1fd' },
    { id: 'lavender', hex: '#d9c6fe' },
    { id: 'peach', hex: '#ffceb3' },
  ];

  const QUOTES = [
    { text: 'Small consistent steps every day beat random bursts of perfection.', author: 'Daily Desk Reminder' },
    { text: 'Protect your energy, romanticize your routine, and ship the work.', author: 'Gen-Z Studio' },
    { text: 'Done is louder than perfect. Mulai dulu, rapikan sambil jalan.', author: 'Creative Fuel' },
    { text: 'Your future self is watching you right now — make them proud.', author: 'Focus Note' },
    { text: 'Istirahat sebentar itu bagian dari produktivitas, bukan kemunduran.', author: 'Mindful Work' },
    { text: 'Stay curious, stay hydrated, and keep building cool things.', author: 'Desk Mantra' },
    { text: 'One focused hour beats five distracted ones. Lock in!', author: 'Deep Work' },
    { text: 'Breathe in calm, breathe out rush. Kamu nggak telat, kamu lagi proses.', author: 'Gentle Pace' },
  ];

  let state = {
    theme: 'bento-glass',
    userName: 'Bestie',
    clock24h: true,
    effect: 'sunbeams',
    kenBurns: true,
    wallpaperMode: 'nature',
    dimLevel: 24,
    blurLevel: 0,
    cardOpacity: 34,
    noteOpacity: 72,
    cardBlur: 18,
    notesLayout: 'compact',
    mood: '🔥 Locked In',
    customQuote: '',
    noteFont: 'hand',
    notes: [],
    todos: [],
    weeklyTodos: {},
    events: {},
    gcalUrls: [],
    meetingAiProvider: 'ollama',
    meetingOllamaModel: '',
    meetingGeminiApiKey: '',
    meetingGeminiModel: 'gemini-2.5-flash',
    wallpaperIndex: 0,
  };

  let gcalEventsByDate = {};
  let gcalStatus = { configured: false, count: 0, syncedAt: '', error: null };

  let saveTimer = null;
  let activeWpLayer = 'a';
  let lastKnownDateKey = dateKey(new Date());
  let calViewYear = new Date().getFullYear();
  let calViewMonth = new Date().getMonth();
  let selectedDateKey = dateKey(new Date());
  let quoteOffset = 0;

  // -------------------- Helpers --------------------
  function dateKey(d) {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function scheduleSave() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      fetch('/api/state', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(state),
      }).catch(() => {});
    }, 320);
  }

  // -------------------- Clock & Date --------------------
  function updateClock() {
    const now = new Date();
    const h24 = now.getHours();
    const min = String(now.getMinutes()).padStart(2, '0');
    const sec = String(now.getSeconds()).padStart(2, '0');

    document.getElementById('clock-hour').textContent = String(h24).padStart(2, '0');
    document.getElementById('clock-min').textContent = min;
    document.getElementById('clock-sec').textContent = sec;

    const dayName = DAYS_ID[now.getDay()];
    const monthName = MONTHS_ID[now.getMonth()];
    document.getElementById('date-line').textContent = `${dayName}, ${now.getDate()} ${monthName} ${now.getFullYear()}`;

    // Dynamic greeting
    let greet = 'Halo';
    if (h24 >= 4 && h24 < 11) greet = 'Selamat pagi';
    else if (h24 >= 11 && h24 < 15) greet = 'Selamat siang';
    else if (h24 >= 15 && h24 < 19) greet = 'Selamat sore';
    else greet = 'Selamat malam';
    const name = (state.userName || 'Bestie').trim();
    document.getElementById('greeting-text').textContent = `${greet}, ${name} ✨`;

    // Automatic Midnight Rollover: refresh calendar, daily quote & daily wallpaper!
    const currentKey = dateKey(now);
    if (currentKey !== lastKnownDateKey) {
      lastKnownDateKey = currentKey;
      selectedDateKey = currentKey;
      calViewYear = now.getFullYear();
      calViewMonth = now.getMonth();
      renderCalendar();
      renderTodos();
      loadNews(currentNewsCat, true);
      loadDailyWallpaper(true);
    }
  }

  // -------------------- Daily Wallpaper --------------------
  function applyWallpaperVisuals() {
    const stage = document.getElementById('wallpaper-stage');
    stage.classList.toggle('ken-burns', !!state.kenBurns);

    const dim = Number(state.dimLevel ?? 24) / 100;
    const overlay = document.getElementById('wp-overlay');
    overlay.style.background = `linear-gradient(180deg, rgba(8,10,18,${(dim + 0.06).toFixed(2)}) 0%, rgba(8,10,18,${Math.max(0, dim - 0.08).toFixed(2)}) 50%, rgba(8,10,18,${(dim + 0.12).toFixed(2)}) 100%)`;

    const blurPx = Number(state.blurLevel ?? 0);
    const f = blurPx > 0 ? `blur(${blurPx}px)` : 'none';
    document.getElementById('wp-a').style.filter = f;
    document.getElementById('wp-b').style.filter = f;
    const vid = document.getElementById('wp-video');
    if (vid) vid.style.filter = f;
  }

  function updateWallpaperModeBadge() {
    const btn = document.getElementById('wp-mode-btn');
    if (!btn) return;
    const info = WP_MODES.find((m) => m.id === (state.wallpaperMode || 'nature')) || WP_MODES[0];
    btn.textContent = info.label;
  }

  function crossfadeWallpaper(url, title, mediaType = 'image') {
    document.getElementById('wp-title').textContent = title || 'Nature Live Wallpaper';
    const layerA = document.getElementById('wp-a');
    const layerB = document.getElementById('wp-b');
    const vid = document.getElementById('wp-video');

    if (!url) {
      layerA.classList.remove('active');
      layerB.classList.remove('active');
      if (vid) { vid.classList.remove('active'); vid.pause(); }
      return;
    }

    if (mediaType === 'video' && vid) {
      if (vid.src !== new URL(url, window.location.origin).href) {
        vid.src = url;
      }
      vid.play().catch(() => {});
      vid.classList.add('active');
      layerA.classList.remove('active');
      layerB.classList.remove('active');
      return;
    }

    if (vid) {
      vid.classList.remove('active');
      vid.pause();
    }

    const preload = new Image();
    preload.onload = () => {
      const nextEl = activeWpLayer === 'a' ? layerB : layerA;
      const curEl = activeWpLayer === 'a' ? layerA : layerB;
      nextEl.style.backgroundImage = `url("${url}")`;
      nextEl.classList.add('active');
      curEl.classList.remove('active');
      activeWpLayer = activeWpLayer === 'a' ? 'b' : 'a';
    };
    preload.src = url;
  }

  async function loadDailyWallpaper(force = false) {
    try {
      const mode = state.wallpaperMode || 'nature';
      const res = await fetch(`/api/wallpaper/today?mode=${encodeURIComponent(mode)}${force ? '&force=1' : ''}`);
      const wp = await res.json();
      crossfadeWallpaper(wp.url, wp.title, wp.mediaType || 'image');
    } catch {
      document.getElementById('wp-title').textContent = 'Ambient Aurora Mesh';
    }
  }

  async function nextWallpaper() {
    const btn = document.getElementById('next-wp-btn');
    btn.style.transform = 'rotate(360deg)';
    setTimeout(() => { btn.style.transform = ''; }, 450);
    try {
      const res = await fetch('/api/wallpaper/next', { method: 'POST' });
      const wp = await res.json();
      state.wallpaperIndex = wp.index ?? 0;
      crossfadeWallpaper(wp.url, wp.title, wp.mediaType || 'image');
    } catch {}
  }

  async function cycleWallpaperMode() {
    const idx = WP_MODES.findIndex((m) => m.id === (state.wallpaperMode || 'nature'));
    const nextMode = WP_MODES[(idx + 1) % WP_MODES.length].id;
    state.wallpaperMode = nextMode;
    updateWallpaperModeBadge();
    try {
      const res = await fetch('/api/wallpaper/mode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode: nextMode }),
      });
      const wp = await res.json();
      state.wallpaperIndex = wp.index ?? 0;
      crossfadeWallpaper(wp.url, wp.title, wp.mediaType || 'image');
    } catch {}
  }

  // -------------------- Weather Badge & 5-Hour Forecast Card --------------------
  function weatherEmoji(code, isDay) {
    if (code === 0) return isDay ? '☀️' : '🌙';
    if (code <= 2) return isDay ? '⛅' : '☁️';
    if (code === 3) return '☁️';
    if (code <= 48) return '🌫️';
    if (code <= 57) return '🌦️';
    if (code <= 67) return '🌧️';
    if (code <= 77) return '❄️';
    if (code <= 82) return '🌦️';
    return '⛈️';
  }

  function weatherDescId(code) {
    if (code === 0) return 'Cerah';
    if (code === 1) return 'Cerah Berawan';
    if (code === 2) return 'Berawan Sebagian';
    if (code === 3) return 'Mendung';
    if (code <= 48) return 'Berkabut';
    if (code <= 55) return 'Gerimis';
    if (code <= 57) return 'Gerimis Dingin';
    if (code <= 61) return 'Hujan Ringan';
    if (code <= 65) return 'Hujan Deras';
    if (code <= 67) return 'Hujan Dingin';
    if (code <= 77) return 'Bersalju';
    if (code <= 82) return 'Hujan Lokal';
    if (code >= 95) return 'Badai Petir';
    return 'Berawan';
  }

  async function loadWeather(force = false) {
    const refreshBtn = document.getElementById('refresh-weather-btn');
    if (force && refreshBtn) {
      refreshBtn.style.transform = 'rotate(360deg)';
      setTimeout(() => { refreshBtn.style.transform = ''; }, 420);
    }

    const cityEl = document.getElementById('weather-card-city');
    const iconEl = document.getElementById('weather-card-icon');
    const tempEl = document.getElementById('weather-card-temp');
    const descEl = document.getElementById('weather-card-desc');
    const metaEl = document.getElementById('weather-card-meta');
    const gridEl = document.getElementById('weather-hourly-grid');

    try {
      const res = await fetch(`/api/weather${force ? '?force=1' : ''}`);
      const w = await res.json();
      if (w && w.ok) {
        const icon = weatherEmoji(w.code, w.isDay);

        if (cityEl) cityEl.textContent = w.city || 'Lokasi Anda';
        if (iconEl) iconEl.textContent = icon;
        if (tempEl) tempEl.textContent = `${w.temp}°C`;
        if (descEl) descEl.textContent = weatherDescId(w.code);
        if (metaEl) {
          const bits = [];
          if (w.feelsLike !== undefined) bits.push(`Terasa ${w.feelsLike}°`);
          if (w.humidity !== undefined) bits.push(`💧 ${w.humidity}%`);
          if (w.windSpeed !== undefined) bits.push(`💨 ${w.windSpeed} km/j`);
          metaEl.textContent = bits.join(' · ') || 'Prakiraan 5 jam ke depan';
        }

        if (gridEl) {
          const hours = Array.isArray(w.hourly) ? w.hourly.slice(0, 5) : [];
          if (hours.length === 0) {
            gridEl.innerHTML = `<div class="agenda-empty" style="grid-column:1/-1">Prakiraan per jam belum tersedia.</div>`;
          } else {
            gridEl.innerHTML = hours.map((h) => {
              const rainProb = Number(h.rainProb || 0);
              const rainClass = rainProb >= 30 ? 'wh-rain wet' : 'wh-rain';
              const hIcon = weatherEmoji(h.code, h.isDay);
              return `
                <div class="weather-hour-col" title="${escapeHtml(h.time)} · ${escapeHtml(weatherDescId(h.code))} · Peluang hujan ${rainProb}%">
                  <span class="wh-time">${escapeHtml(h.time)}</span>
                  <span class="wh-icon">${hIcon}</span>
                  <span class="wh-temp">${h.temp}°</span>
                  <span class="${rainClass}">💧${rainProb}%</span>
                </div>
              `;
            }).join('');
          }
        }
      } else if (gridEl) {
        if (descEl) descEl.textContent = 'Gagal memuat cuaca';
        gridEl.innerHTML = `<div class="agenda-empty" style="grid-column:1/-1">Klik ↻ untuk coba muat ulang cuaca.</div>`;
      }
    } catch {
      if (descEl) descEl.textContent = 'Offline';
      if (gridEl) {
        gridEl.innerHTML = `<div class="agenda-empty" style="grid-column:1/-1">Cuaca akan dimuat saat terhubung internet.</div>`;
      }
    }
  }

  // -------------------- Theme & Mood --------------------
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    document.querySelectorAll('.theme-dot').forEach((dot) => {
      dot.classList.toggle('active', dot.dataset.theme === theme);
    });
  }

  function renderMood() {
    document.getElementById('mood-text').textContent = state.mood || MOODS[0];
  }

  // -------------------- Live Indonesia News --------------------
  let currentNewsCat = 'top';

  async function loadNews(cat = currentNewsCat, force = false) {
    currentNewsCat = cat;
    document.querySelectorAll('.news-tab').forEach((tab) => {
      tab.classList.toggle('active', tab.dataset.cat === currentNewsCat);
    });

    const listEl = document.getElementById('news-list');
    if (!listEl) return;
    if (force) {
      const btn = document.getElementById('refresh-news-btn');
      if (btn) {
        btn.style.transform = 'rotate(360deg)';
        setTimeout(() => { btn.style.transform = ''; }, 420);
      }
    }

    try {
      const res = await fetch(`/api/news?cat=${encodeURIComponent(currentNewsCat)}${force ? '&force=1' : ''}`);
      const data = await res.json();
      const items = data.items || [];
      if (items.length === 0) {
        listEl.innerHTML = `<div class="agenda-empty">Belum dapat memuat berita — coba klik ↻ lagi.</div>`;
        return;
      }
      listEl.innerHTML = '';
      items.forEach((item) => {
        const card = document.createElement('button');
        card.className = 'news-item';
        card.title = `${item.title} (${item.source})`;
        card.innerHTML = `
          <div class="news-headline">${escapeHtml(item.title)}</div>
          <div class="news-meta">
            <span class="news-source">${escapeHtml(item.source)}</span>
            <span class="news-time">${escapeHtml(item.timeAgo || '')}</span>
          </div>
        `;
        card.addEventListener('click', () => {
          if (item.link) {
            fetch('/api/open-url', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ url: item.link }),
            }).catch(() => {});
          }
        });
        listEl.appendChild(card);
      });
    } catch {
      listEl.innerHTML = `<div class="agenda-empty">Offline — berita akan dimuat saat terhubung internet.</div>`;
    }
  }

  // -------------------- Sticky Notes Wallboard --------------------
  let draggedNoteId = null;

  function renderNotes() {
    const grid = document.getElementById('notes-grid');
    grid.classList.toggle('font-sans', state.noteFont === 'sans');
    document.getElementById('note-font-btn').textContent = state.noteFont === 'sans' ? 'Aa Clean' : 'Aa Hand';

    // Sort pinned notes first while keeping relative order
    const sorted = [...state.notes].sort((a, b) => Number(!!b.pinned) - Number(!!a.pinned));
    document.getElementById('notes-count').textContent = `${sorted.length} notes`;

    grid.innerHTML = '';
    sorted.forEach((note) => {
      const card = document.createElement('div');
      card.className = 'sticky-note';
      card.dataset.color = note.color || 'butter';
      card.dataset.id = note.id;
      card.draggable = true;
      card.style.setProperty('--tilt', `${note.tilt ?? 0}deg`);

      const colorsHtml = NOTE_COLORS.map(
        (c) =>
          `<button class="note-color-dot" data-color="${c.id}" style="background:${c.hex}" title="Ubah warna"></button>`
      ).join('');

      card.innerHTML = `
        <div class="note-top-bar">
          <input class="note-title-input" type="text" placeholder="Judul catatan..." value="${escapeHtml(note.title || '')}" />
        </div>
        <textarea class="note-body-input" placeholder="Tulis catatan, ide, atau pengingat di sini...">${escapeHtml(note.body || '')}</textarea>
        <div class="note-footer">
          <div class="note-colors">${colorsHtml}</div>
          <div class="note-actions">
            <button class="note-btn pin-btn ${note.pinned ? 'pinned' : ''}" title="Sematkan ke atas">📌</button>
            <button class="note-btn del-btn" title="Hapus sticky note">✕</button>
          </div>
        </div>
      `;

      const titleInput = card.querySelector('.note-title-input');
      const bodyInput = card.querySelector('.note-body-input');

      titleInput.addEventListener('input', (e) => {
        note.title = e.target.value;
        note.updatedAt = new Date().toISOString();
        scheduleSave();
      });

      bodyInput.addEventListener('input', (e) => {
        note.body = e.target.value;
        note.updatedAt = new Date().toISOString();
        scheduleSave();
      });

      // Prevent drag when typing inside inputs
      [titleInput, bodyInput].forEach((el) => {
        el.addEventListener('mousedown', () => { card.draggable = false; });
        el.addEventListener('mouseup', () => { card.draggable = true; });
        el.addEventListener('blur', () => { card.draggable = true; });
      });

      card.querySelectorAll('.note-color-dot').forEach((dot) => {
        dot.addEventListener('click', () => {
          note.color = dot.dataset.color;
          card.dataset.color = note.color;
          scheduleSave();
        });
      });

      card.querySelector('.pin-btn').addEventListener('click', () => {
        note.pinned = !note.pinned;
        scheduleSave();
        renderNotes();
      });

      card.querySelector('.del-btn').addEventListener('click', () => {
        state.notes = state.notes.filter((n) => n.id !== note.id);
        scheduleSave();
        renderNotes();
      });

      // Drag and drop reorder
      card.addEventListener('dragstart', () => {
        draggedNoteId = note.id;
        card.classList.add('dragging');
      });
      card.addEventListener('dragend', () => {
        draggedNoteId = null;
        card.classList.remove('dragging');
        document.querySelectorAll('.sticky-note.drag-over').forEach((el) => el.classList.remove('drag-over'));
      });
      card.addEventListener('dragover', (e) => {
        e.preventDefault();
        if (draggedNoteId && draggedNoteId !== note.id) {
          card.classList.add('drag-over');
        }
      });
      card.addEventListener('dragleave', () => card.classList.remove('drag-over'));
      card.addEventListener('drop', (e) => {
        e.preventDefault();
        card.classList.remove('drag-over');
        if (!draggedNoteId || draggedNoteId === note.id) return;
        const fromIdx = state.notes.findIndex((n) => n.id === draggedNoteId);
        const toIdx = state.notes.findIndex((n) => n.id === note.id);
        if (fromIdx === -1 || toIdx === -1) return;
        const [moved] = state.notes.splice(fromIdx, 1);
        state.notes.splice(toIdx, 0, moved);
        scheduleSave();
        renderNotes();
      });

      grid.appendChild(card);
    });
  }

  function addNewNote() {
    const colorPool = NOTE_COLORS.map((c) => c.id);
    const color = colorPool[state.notes.length % colorPool.length];
    const tilt = Number(((Math.random() * 2.6) - 1.3).toFixed(2));
    const newNote = {
      id: `note-${Date.now()}`,
      title: '',
      body: '',
      color,
      pinned: false,
      tilt,
      updatedAt: new Date().toISOString(),
    };
    state.notes.unshift(newNote);
    scheduleSave();
    renderNotes();
    const firstInput = document.querySelector(`.sticky-note[data-id="${newNote.id}"] .note-title-input`);
    if (firstInput) firstInput.focus();
  }

  // -------------------- Interactive Calendar + Agenda --------------------
  function renderCalendar() {
    document.getElementById('cal-month-title').textContent = `${MONTHS_ID[calViewMonth]} ${calViewYear}`;
    const container = document.getElementById('cal-days');
    container.innerHTML = '';

    const todayStr = dateKey(new Date());
    const firstOfMonth = new Date(calViewYear, calViewMonth, 1);
    // Monday-first grid: Mon=0 .. Sun=6
    const startOffset = (firstOfMonth.getDay() + 6) % 7;
    const daysInMonth = new Date(calViewYear, calViewMonth + 1, 0).getDate();
    const prevMonthDays = new Date(calViewYear, calViewMonth, 0).getDate();

    const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

    for (let i = 0; i < totalCells; i++) {
      let cellDate;
      let otherMonth = false;
      if (i < startOffset) {
        cellDate = new Date(calViewYear, calViewMonth - 1, prevMonthDays - startOffset + i + 1);
        otherMonth = true;
      } else if (i >= startOffset + daysInMonth) {
        cellDate = new Date(calViewYear, calViewMonth + 1, i - (startOffset + daysInMonth) + 1);
        otherMonth = true;
      } else {
        cellDate = new Date(calViewYear, calViewMonth, i - startOffset + 1);
      }

      const key = dateKey(cellDate);
      const localEvents = state.events[key] || [];
      const googleEvents = gcalEventsByDate[key] || [];
      const dow = cellDate.getDay();
      const isWeekend = dow === 0 || dow === 6;

      const btn = document.createElement('button');
      btn.className = 'cal-day';
      if (otherMonth) btn.classList.add('other-month');
      if (isWeekend && !otherMonth) btn.classList.add('weekend');
      if (key === todayStr) btn.classList.add('today');
      if (key === selectedDateKey) btn.classList.add('selected');

      btn.innerHTML = `<span>${cellDate.getDate()}</span>`;
      if (localEvents.length > 0 || googleEvents.length > 0) {
        const dots = document.createElement('div');
        dots.className = 'cal-dots';
        const mergedDots = [
          ...googleEvents.slice(0, 2).map(() => 'google'),
          ...localEvents.slice(0, 2).map(() => 'local'),
        ].slice(0, 3);
        mergedDots.forEach((kind) => {
          const dot = document.createElement('span');
          dot.className = kind === 'google' ? 'cal-dot google' : 'cal-dot';
          dots.appendChild(dot);
        });
        btn.appendChild(dots);
      }

      btn.addEventListener('click', () => {
        selectedDateKey = key;
        if (otherMonth) {
          calViewYear = cellDate.getFullYear();
          calViewMonth = cellDate.getMonth();
        }
        renderCalendar();
      });

      container.appendChild(btn);
    }

    renderAgenda();
  }

  function renderAgenda() {
    const todayStr = dateKey(new Date());
    const [y, m, d] = selectedDateKey.split('-').map(Number);
    const label = selectedDateKey === todayStr
      ? 'Jadwal Hari Ini'
      : `Jadwal ${d} ${MONTHS_ID[m - 1]}`;
    document.getElementById('agenda-date-label').textContent = label;

    const localList = (state.events[selectedDateKey] || []).map((ev) => ({ ...ev, source: 'local' }));
    const googleList = (gcalEventsByDate[selectedDateKey] || []).map((ev) => ({ ...ev, source: 'google' }));
    const list = [...googleList, ...localList].sort((a, b) => {
      const ta = a.allDay ? '00:00' : (a.time || '99:99');
      const tb = b.allDay ? '00:00' : (b.time || '99:99');
      return ta.localeCompare(tb);
    });
    document.getElementById('agenda-count').textContent = `${list.length} acara`;

    const container = document.getElementById('agenda-list');
    container.innerHTML = '';

    if (list.length === 0) {
      const nextUp = (gcalStatus.upcoming || [])[0];
      if (nextUp && selectedDateKey === todayStr) {
        const [, nm, nd] = nextUp.date.split('-').map(Number);
        container.innerHTML = `
          <div class="agenda-empty">Tidak ada agenda hari ini — berikutnya:</div>
          <div class="agenda-item google-event">
            <span class="gcal-badge">NEXT</span>
            <span class="agenda-time">${nd} ${MONTHS_ID[nm - 1].slice(0, 3)} ${escapeHtml(nextUp.time)}</span>
            <span class="agenda-title" title="${escapeHtml(nextUp.title)}">${escapeHtml(nextUp.title)}</span>
          </div>
        `;
      } else {
        container.innerHTML = `<div class="agenda-empty">Belum ada agenda — santai atau tambah jadwal baru ✨</div>`;
      }
      return;
    }

    list.forEach((ev) => {
      const row = document.createElement('div');
      const isGoogle = ev.source === 'google';
      row.className = isGoogle ? 'agenda-item google-event' : 'agenda-item';
      const timeLabel = ev.endTime && !ev.allDay ? `${ev.time}–${ev.endTime}` : (ev.time || '--:--');
      if (isGoogle) {
        row.innerHTML = `
          <span class="gcal-badge" title="Google Calendar">G</span>
          <span class="agenda-time">${escapeHtml(timeLabel)}</span>
          <span class="agenda-title" title="${escapeHtml(ev.title)}">${escapeHtml(ev.title)}</span>
          ${ev.meetLink ? `<button class="join-meet-btn" title="Buka link meeting">Join</button>` : ''}
        `;
        const joinBtn = row.querySelector('.join-meet-btn');
        if (joinBtn) {
          joinBtn.addEventListener('click', () => {
            fetch('/api/open-url', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ url: ev.meetLink }),
            }).catch(() => {});
          });
        }
      } else {
        row.innerHTML = `
          <span class="agenda-time">${escapeHtml(timeLabel)}</span>
          <span class="agenda-title">${escapeHtml(ev.title)}</span>
          <button class="agenda-del" title="Hapus jadwal">✕</button>
        `;
        row.querySelector('.agenda-del').addEventListener('click', () => {
          state.events[selectedDateKey] = (state.events[selectedDateKey] || []).filter((x) => x.id !== ev.id);
          if (state.events[selectedDateKey].length === 0) delete state.events[selectedDateKey];
          scheduleSave();
          renderCalendar();
        });
      }
      container.appendChild(row);
    });
  }

  async function loadGoogleCalendar(force = false) {
    const pill = document.getElementById('gcal-status-btn');
    const pillText = document.getElementById('gcal-status-text');
    const badge = document.getElementById('setting-gcal-badge');
    if (force && pillText) pillText.textContent = 'Syncing...';

    try {
      const res = await fetch(`/api/gcal${force ? '?force=1' : ''}`);
      const data = await res.json();
      gcalEventsByDate = data.eventsByDate || {};
      gcalStatus = data;

      if (data.configured && data.ok) {
        pill.classList.add('connected');
        pillText.textContent = `Google · ${data.count}`;
        const acc = data.account ? `${data.account} · ` : '';
        if (badge) badge.textContent = `✓ ${acc}${data.count} acara (${data.syncedAt})`;
      } else if (data.error) {
        pill.classList.remove('connected');
        pillText.textContent = 'Sync Error';
        if (badge) badge.textContent = data.error;
      } else {
        pill.classList.remove('connected');
        pillText.textContent = '+ Google';
        if (badge) badge.textContent = 'Belum disambung';
      }
      renderCalendar();
      checkMeetingReminders();
    } catch {
      if (pillText) pillText.textContent = '+ Google';
    }
  }

  // -------------------- 1-Minute Pre-Meeting Reminder Banner & Chime --------------------
  const alertedMeetings = new Set();
  let activeAlertEvent = null;
  let activeAlertStartMs = 0;

  function playMeetingChime() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const pattern = [
        { freq: 587.33, t: 0.0 },
        { freq: 880.0, t: 0.14 },
        { freq: 1174.66, t: 0.28 },
        { freq: 880.0, t: 0.62 },
        { freq: 1174.66, t: 0.76 },
      ];
      pattern.forEach(({ freq, t }) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.value = freq;
        const start = ctx.currentTime + t;
        gain.gain.setValueAtTime(0.001, start);
        gain.gain.exponentialRampToValueAtTime(0.16, start + 0.04);
        gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.55);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(start);
        osc.stop(start + 0.6);
      });
    } catch {}
  }

  function showMeetingAlert(ev, startMs = 0) {
    activeAlertEvent = ev;
    activeAlertStartMs = startMs;
    const banner = document.getElementById('meeting-alert-banner');
    const kicker = document.getElementById('meeting-alert-kicker');
    const titleEl = document.getElementById('meeting-alert-title');
    const joinBtn = document.getElementById('meeting-alert-join');
    if (!banner) return;

    titleEl.textContent = `${ev.time ? ev.time + ' · ' : ''}${ev.title || 'Meeting / Agenda'}`;
    if (startMs > 0) {
      const secLeft = Math.max(0, Math.round((startMs - Date.now()) / 1000));
      kicker.textContent = secLeft > 0 ? `MEETING DIMULAI DALAM ${secLeft} DETIK` : 'MEETING SEDANG DIMULAI SEKARANG!';
    } else {
      kicker.textContent = 'MEETING 1 MENIT LAGI';
    }

    if (ev.meetLink) {
      joinBtn.classList.remove('hidden');
      joinBtn.onclick = () => {
        fetch('/api/open-url', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: ev.meetLink }),
        }).catch(() => {});
        dismissMeetingAlert();
      };
    } else {
      joinBtn.classList.add('hidden');
      joinBtn.onclick = null;
    }

    banner.classList.remove('hidden');
    playMeetingChime();
  }

  function dismissMeetingAlert() {
    activeAlertEvent = null;
    activeAlertStartMs = 0;
    const banner = document.getElementById('meeting-alert-banner');
    if (banner) banner.classList.add('hidden');
  }

  function checkMeetingReminders() {
    // Update live countdown if banner is already visible
    if (activeAlertEvent && activeAlertStartMs > 0) {
      const diffSec = Math.round((activeAlertStartMs - Date.now()) / 1000);
      const kicker = document.getElementById('meeting-alert-kicker');
      if (diffSec < -180) {
        dismissMeetingAlert();
      } else if (kicker) {
        kicker.textContent = diffSec > 0 ? `MEETING DIMULAI DALAM ${diffSec} DETIK` : 'MEETING SEDANG DIMULAI SEKARANG!';
      }
    }

    if (state.meetingNotify === false) return;

    const now = new Date();
    const today = dateKey(now);
    const gcalList = (gcalEventsByDate[today] || []).filter((e) => !e.allDay && !e.isHoliday);
    const localList = state.events[today] || [];
    const candidates = [...gcalList, ...localList];

    for (const ev of candidates) {
      const tStr = String(ev.time || '').trim();
      if (!/^\d{2}:\d{2}$/.test(tStr)) continue;
      const [hh, mm] = tStr.split(':').map(Number);
      const startDate = new Date(now.getFullYear(), now.getMonth(), now.getDate(), hh, mm, 0, 0);
      const diffSec = (startDate.getTime() - now.getTime()) / 1000;

      // Fire alert right at 1 minute before meeting starts (0..65 seconds window)
      if (diffSec >= 0 && diffSec <= 65) {
        const key = `${today}|${tStr}|${ev.title || ''}`;
        if (!alertedMeetings.has(key)) {
          alertedMeetings.add(key);
          showMeetingAlert(ev, startDate.getTime());
        }
      }
    }
  }

  // -------------------- Weekly Checklist (Multi-Week Archive & Planner) --------------------
  const WEEK_DAY_SHORT = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
  let selectedWeekDay = 'all';
  let weekOffset = 0; // 0 = minggu ini, -1 = minggu lalu, +1 = minggu depan

  function getMondayForOffset(offset = 0) {
    const now = new Date();
    const dow = now.getDay(); // 0=Sun..6=Sat
    const mondayOffset = (dow + 6) % 7;
    return new Date(now.getFullYear(), now.getMonth(), now.getDate() - mondayOffset + offset * 7);
  }

  function getWeekKey(offset = 0) {
    return dateKey(getMondayForOffset(offset));
  }

  function ensureWeeklyTodosMigrated() {
    if (!state.weeklyTodos || typeof state.weeklyTodos !== 'object') {
      state.weeklyTodos = {};
    }
    const curKey = getWeekKey(0);
    // Migrate legacy flat state.todos into current week once without losing any tasks
    if (Array.isArray(state.todos) && state.todos.length > 0 && !state.weeklyTodos[curKey]) {
      state.weeklyTodos[curKey] = state.todos.map((t) => ({ ...t }));
      state.todos = [];
      scheduleSave();
    }
  }

  function getActiveWeekTodos() {
    ensureWeeklyTodosMigrated();
    const key = getWeekKey(weekOffset);
    if (!Array.isArray(state.weeklyTodos[key])) {
      state.weeklyTodos[key] = [];
    }
    return state.weeklyTodos[key];
  }

  function updateWeekRangeHeader() {
    const now = new Date();
    const mon = getMondayForOffset(weekOffset);
    const fri = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 4);
    const fmt = (d) => `${d.getDate()} ${MONTHS_ID[d.getMonth()].slice(0, 3)}`;
    const lbl = document.getElementById('week-range-label');
    if (lbl) lbl.textContent = `${fmt(mon)} – ${fmt(fri)}`;

    const curBtn = document.getElementById('week-current');
    if (curBtn) {
      if (weekOffset === 0) curBtn.textContent = 'Minggu Ini';
      else if (weekOffset === -1) curBtn.textContent = 'Minggu Lalu';
      else if (weekOffset === 1) curBtn.textContent = 'Minggu Depan';
      else if (weekOffset < -1) curBtn.textContent = `${Math.abs(weekOffset)} Mgg Lalu`;
      else curBtn.textContent = `+${weekOffset} Minggu`;
    }

    const todayShort = WEEK_DAY_SHORT[now.getDay()];
    document.querySelectorAll('.week-tab').forEach((tab) => {
      tab.classList.toggle('today-pill', weekOffset === 0 && tab.dataset.day === todayShort);
      tab.classList.toggle('active', tab.dataset.day === selectedWeekDay);
    });

    const input = document.getElementById('todo-input');
    if (input) {
      const scope = weekOffset === 0 ? 'minggu ini' : weekOffset < 0 ? 'minggu lalu' : 'minggu ini';
      input.placeholder =
        selectedWeekDay === 'all'
          ? `+ Tambah target ${scope}...`
          : `+ Tambah target ${selectedWeekDay} (${fmt(mon)})...`;
    }
  }

  function renderTodos() {
    updateWeekRangeHeader();
    const list = document.getElementById('todo-list');
    const weekKey = getWeekKey(weekOffset);
    const allTodos = getActiveWeekTodos();
    const totalDone = allTodos.filter((t) => t.done).length;
    const unfinished = allTodos.filter((t) => !t.done).length;
    document.getElementById('todo-progress').textContent = `${totalDone}/${allTodos.length}`;

    const pct = allTodos.length > 0 ? Math.round((totalDone / allTodos.length) * 100) : 0;
    const bar = document.getElementById('week-todo-bar');
    if (bar) bar.style.width = `${pct}%`;

    // Show bulk move button whenever the viewed week has unfinished tasks
    const carryBtn = document.getElementById('carry-over-btn');
    if (carryBtn) {
      carryBtn.classList.toggle('hidden', unfinished === 0);
      if (weekOffset < 0) {
        carryBtn.textContent = '↪ Ke Minggu Ini';
        carryBtn.title = 'Pindahkan semua tugas belum selesai ke Minggu Ini';
      } else {
        carryBtn.textContent = '↪ Minggu Depan';
        carryBtn.title = 'Pindahkan semua tugas belum selesai ke minggu berikutnya';
      }
    }

    const visible =
      selectedWeekDay === 'all'
        ? allTodos
        : allTodos.filter((t) => (t.day || 'Week') === selectedWeekDay);

    list.innerHTML = '';
    if (visible.length === 0) {
      let msg = 'Weekly checklist kosong — tambahkan target minggu ini!';
      if (weekOffset < 0) {
        msg = selectedWeekDay === 'all'
          ? 'Tidak ada catatan checklist tersimpan di minggu ini.'
          : `Tidak ada tugas hari ${selectedWeekDay} di minggu ini.`;
      } else if (selectedWeekDay !== 'all') {
        msg = `Belum ada target untuk hari ${selectedWeekDay} ✨`;
      }
      list.innerHTML = `<div class="agenda-empty">${msg}</div>`;
      return;
    }

    const WORK_DAY_CYCLE = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Week'];
    let draggedTodoId = null;

    visible.forEach((todo) => {
      const item = document.createElement('div');
      item.className = `todo-item ${todo.done ? 'done' : ''}`;
      item.draggable = true;
      item.dataset.id = todo.id;
      const dayTag = todo.day || 'Week';
      item.innerHTML = `
        <span class="todo-drag-handle" title="Seret ke atas / bawah untuk ubah urutan">⋮⋮</span>
        <button class="todo-check" title="Tandai selesai">${todo.done ? '✓' : ''}</button>
        <button class="todo-day-badge" title="Klik untuk ubah hari (${escapeHtml(dayTag)})">${escapeHtml(dayTag)}</button>
        <span class="todo-text" title="Klik untuk edit teks tugas">${escapeHtml(todo.text)}</span>
        ${!todo.done ? `<button class="todo-move-btn" title="Pindahkan tugas ini ke minggu berikutnya">→</button>` : ''}
        <button class="agenda-del" title="Hapus tugas">✕</button>
      `;
      item.querySelector('.todo-check').addEventListener('click', () => {
        todo.done = !todo.done;
        scheduleSave();
        renderTodos();
      });

      // Drag-and-drop reorder up/down
      item.addEventListener('dragstart', (e) => {
        if (item.querySelector('.todo-edit-input')) {
          e.preventDefault();
          return;
        }
        draggedTodoId = todo.id;
        item.classList.add('dragging');
        e.dataTransfer.effectAllowed = 'move';
        try { e.dataTransfer.setData('text/plain', todo.id); } catch {}
      });
      item.addEventListener('dragend', () => {
        draggedTodoId = null;
        item.classList.remove('dragging');
        document.querySelectorAll('.todo-item.drag-over-top, .todo-item.drag-over-bottom').forEach((el) => {
          el.classList.remove('drag-over-top', 'drag-over-bottom');
        });
      });
      item.addEventListener('dragover', (e) => {
        e.preventDefault();
        if (!draggedTodoId || draggedTodoId === todo.id) return;
        const rect = item.getBoundingClientRect();
        const isAfter = e.clientY > rect.top + rect.height / 2;
        item.classList.toggle('drag-over-top', !isAfter);
        item.classList.toggle('drag-over-bottom', isAfter);
      });
      item.addEventListener('dragleave', () => {
        item.classList.remove('drag-over-top', 'drag-over-bottom');
      });
      item.addEventListener('drop', (e) => {
        e.preventDefault();
        item.classList.remove('drag-over-top', 'drag-over-bottom');
        if (!draggedTodoId || draggedTodoId === todo.id) return;
        const rect = item.getBoundingClientRect();
        const isAfter = e.clientY > rect.top + rect.height / 2;
        const fromIdx = allTodos.findIndex((t) => t.id === draggedTodoId);
        if (fromIdx === -1) return;
        const [moved] = allTodos.splice(fromIdx, 1);
        const toIdx = allTodos.findIndex((t) => t.id === todo.id);
        if (toIdx === -1) {
          allTodos.push(moved);
        } else {
          allTodos.splice(isAfter ? toIdx + 1 : toIdx, 0, moved);
        }
        scheduleSave();
        renderTodos();
      });

      // Click day badge to cycle Sen -> Sel -> Rab -> Kam -> Jum -> Week
      item.querySelector('.todo-day-badge').addEventListener('click', () => {
        const curIdx = WORK_DAY_CYCLE.indexOf(todo.day || 'Week');
        todo.day = WORK_DAY_CYCLE[(curIdx + 1) % WORK_DAY_CYCLE.length];
        scheduleSave();
        renderTodos();
      });

      // Click task text for inline editing
      const textEl = item.querySelector('.todo-text');
      textEl.addEventListener('click', () => {
        item.draggable = false;
        const input = document.createElement('input');
        input.type = 'text';
        input.className = 'todo-edit-input';
        input.value = todo.text;
        input.maxLength = 90;
        textEl.replaceWith(input);
        input.focus();
        input.select();

        let committed = false;
        const commit = () => {
          if (committed) return;
          committed = true;
          const nextText = input.value.trim();
          if (nextText && nextText !== todo.text) {
            todo.text = nextText;
            scheduleSave();
          }
          renderTodos();
        };

        input.addEventListener('blur', commit);
        input.addEventListener('keydown', (ev) => {
          if (ev.key === 'Enter') {
            ev.preventDefault();
            input.blur();
          } else if (ev.key === 'Escape') {
            committed = true;
            renderTodos();
          }
        });
      });

      const moveBtn = item.querySelector('.todo-move-btn');
      if (moveBtn) {
        moveBtn.addEventListener('click', () => {
          const nextOffset = weekOffset < 0 ? 0 : weekOffset + 1;
          const dstKey = getWeekKey(nextOffset);
          if (!Array.isArray(state.weeklyTodos[dstKey])) state.weeklyTodos[dstKey] = [];
          state.weeklyTodos[dstKey].push({
            id: `todo-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            text: todo.text,
            day: 'Sen',
            done: false,
          });
          state.weeklyTodos[weekKey] = allTodos.filter((t) => t.id !== todo.id);
          scheduleSave();
          renderTodos();
        });
      }
      item.querySelector('.agenda-del').addEventListener('click', () => {
        state.weeklyTodos[weekKey] = allTodos.filter((t) => t.id !== todo.id);
        scheduleSave();
        renderTodos();
      });
      list.appendChild(item);
    });
  }

  // -------------------- Live Ambient Canvas Engine --------------------
  const canvas = document.getElementById('ambient-canvas');
  const ctx = canvas.getContext('2d');
  let particles = [];
  let animTime = 0;

  function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    initParticles();
  }

  function initParticles() {
    particles = [];
    const w = canvas.width;
    const h = canvas.height;
    const effect = state.effect || 'sunbeams';

    if (effect === 'sunbeams') {
      // Sunlit floating forest pollen / golden dust motes
      for (let i = 0; i < 48; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1.2 + Math.random() * 2.8,
          vx: 0.12 + Math.random() * 0.25,
          vy: -0.08 - Math.random() * 0.22,
          phase: Math.random() * Math.PI * 2,
          alpha: 0.18 + Math.random() * 0.4,
        });
      }
    } else if (effect === 'mist') {
      // Soft rolling mountain cloud/mist puffs
      for (let i = 0; i < 12; i++) {
        particles.push({
          x: Math.random() * (w + 600) - 300,
          y: h * (0.28 + Math.random() * 0.62),
          rx: 260 + Math.random() * 340,
          ry: 70 + Math.random() * 95,
          vx: 0.18 + Math.random() * 0.34,
          alpha: 0.055 + Math.random() * 0.075,
        });
      }
    } else if (effect === 'leaves') {
      const leafColors = [
        'rgba(154, 214, 140, 0.72)',
        'rgba(218, 198, 118, 0.7)',
        'rgba(126, 186, 120, 0.68)',
        'rgba(235, 168, 108, 0.68)',
      ];
      for (let i = 0; i < 30; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          size: 7 + Math.random() * 8,
          vx: 0.45 + Math.random() * 0.85,
          vy: 0.55 + Math.random() * 0.85,
          rot: Math.random() * Math.PI * 2,
          vrot: (Math.random() - 0.5) * 0.04,
          sway: Math.random() * Math.PI * 2,
          color: leafColors[i % leafColors.length],
        });
      }
    } else if (effect === 'fireflies') {
      for (let i = 0; i < 42; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1.8 + Math.random() * 4.5,
          vx: (Math.random() - 0.5) * 0.45,
          vy: -0.15 - Math.random() * 0.35,
          phase: Math.random() * Math.PI * 2,
          hue: Math.random() > 0.5 ? 36 : 20,
        });
      }
    } else if (effect === 'rain') {
      for (let i = 0; i < 95; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          len: 14 + Math.random() * 22,
          speed: 7 + Math.random() * 7,
          alpha: 0.14 + Math.random() * 0.24,
        });
      }
    } else if (effect === 'snow') {
      for (let i = 0; i < 90; i++) {
        const depth = Math.random();
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1.2 + depth * 3.6,
          vy: 0.45 + depth * 1.35,
          vx: -0.15 + Math.random() * 0.45,
          swayAmp: 0.25 + depth * 0.65,
          swaySpeed: 0.8 + Math.random() * 1.1,
          phase: Math.random() * Math.PI * 2,
          alpha: 0.28 + depth * 0.56,
        });
      }
    } else if (effect === 'petals') {
      for (let i = 0; i < 34; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          size: 5 + Math.random() * 7,
          vx: 0.4 + Math.random() * 0.8,
          vy: 0.6 + Math.random() * 0.9,
          rot: Math.random() * Math.PI * 2,
          vrot: (Math.random() - 0.5) * 0.03,
          color: Math.random() > 0.5 ? 'rgba(255, 206, 224, 0.58)' : 'rgba(255, 236, 210, 0.52)',
        });
      }
    }
  }

  function renderAmbientLoop() {
    animTime += 0.012;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const effect = state.effect || 'sunbeams';

    if (effect === 'sunbeams') {
      // Soft diagonal animated forest god-rays from upper-left
      ctx.save();
      for (let i = 0; i < 4; i++) {
        const sway = Math.sin(animTime * 0.45 + i * 1.4) * 55;
        const x0 = w * (0.14 + i * 0.2) + sway;
        const rayW = 140 + i * 35;
        const grad = ctx.createLinearGradient(x0, 0, x0 + 260, h * 0.85);
        const alpha = 0.055 + 0.03 * Math.sin(animTime * 0.8 + i);
        grad.addColorStop(0, `rgba(255, 244, 210, ${alpha.toFixed(3)})`);
        grad.addColorStop(0.65, `rgba(255, 236, 188, ${(alpha * 0.45).toFixed(3)})`);
        grad.addColorStop(1, 'rgba(255, 236, 188, 0)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(x0, 0);
        ctx.lineTo(x0 + rayW, 0);
        ctx.lineTo(x0 + rayW + 340, h);
        ctx.lineTo(x0 + 220, h);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
      // Drifting sunlit golden pollen motes
      for (const p of particles) {
        p.x += p.vx + Math.sin(animTime + p.phase) * 0.22;
        p.y += p.vy + Math.cos(animTime * 0.8 + p.phase) * 0.1;
        if (p.y < -15) { p.y = h + 15; p.x = Math.random() * w; }
        if (p.x > w + 15) { p.x = -15; p.y = Math.random() * h; }
        const a = p.alpha * (0.55 + 0.45 * Math.sin(animTime * 1.8 + p.phase));
        const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 2.8);
        g.addColorStop(0, `rgba(255, 248, 214, ${a.toFixed(3)})`);
        g.addColorStop(1, 'rgba(255, 240, 180, 0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 2.8, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (effect === 'mist') {
      for (const p of particles) {
        p.x += p.vx;
        if (p.x - p.rx > w + 80) p.x = -p.rx - 80;
        ctx.save();
        ctx.translate(p.x, p.y + Math.sin(animTime * 0.35 + p.rx) * 14);
        ctx.scale(1, p.ry / p.rx);
        const g = ctx.createRadialGradient(0, 0, 0, 0, 0, p.rx);
        g.addColorStop(0, `rgba(236, 246, 255, ${p.alpha})`);
        g.addColorStop(0.55, `rgba(224, 240, 250, ${(p.alpha * 0.45).toFixed(3)})`);
        g.addColorStop(1, 'rgba(224, 240, 250, 0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(0, 0, p.rx, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    } else if (effect === 'leaves') {
      for (const p of particles) {
        p.x += p.vx + Math.sin(animTime * 1.5 + p.sway) * 0.7;
        p.y += p.vy;
        p.rot += p.vrot;
        if (p.y > h + 25) { p.y = -25; p.x = Math.random() * w; }
        if (p.x > w + 25) p.x = -25;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.moveTo(-p.size, 0);
        ctx.quadraticCurveTo(0, -p.size * 0.72, p.size, 0);
        ctx.quadraticCurveTo(0, p.size * 0.72, -p.size, 0);
        ctx.fill();
        ctx.restore();
      }
    } else if (effect === 'fireflies') {
      for (const p of particles) {
        p.x += p.vx + Math.sin(animTime + p.phase) * 0.25;
        p.y += p.vy;
        if (p.y < -20) { p.y = h + 20; p.x = Math.random() * w; }
        if (p.x < -20) p.x = w + 20;
        if (p.x > w + 20) p.x = -20;
        const glow = 0.22 + 0.52 * (0.5 + 0.5 * Math.sin(animTime * 2.2 + p.phase));
        const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 3.8);
        grad.addColorStop(0, `hsla(${p.hue}, 100%, 82%, ${glow})`);
        grad.addColorStop(1, `hsla(${p.hue}, 100%, 70%, 0)`);
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 3.8, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (effect === 'rain') {
      ctx.lineWidth = 1.2;
      for (const p of particles) {
        ctx.strokeStyle = `rgba(210, 232, 255, ${p.alpha})`;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(p.x - p.len * 0.18, p.y + p.len);
        ctx.stroke();
        p.x -= p.speed * 0.18;
        p.y += p.speed;
        if (p.y > h) { p.y = -25; p.x = Math.random() * (w + 150); }
      }
    } else if (effect === 'snow') {
      for (const p of particles) {
        p.x += p.vx + Math.sin(animTime * p.swaySpeed + p.phase) * p.swayAmp;
        p.y += p.vy;
        if (p.y > h + 12) { p.y = -12; p.x = Math.random() * w; }
        if (p.x > w + 12) p.x = -12;
        if (p.x < -12) p.x = w + 12;

        const twinkle = 0.82 + 0.18 * Math.sin(animTime * 2.1 + p.phase);
        const a = p.alpha * twinkle;
        const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 1.8);
        grad.addColorStop(0, `rgba(255, 255, 255, ${a.toFixed(3)})`);
        grad.addColorStop(0.55, `rgba(232, 245, 255, ${(a * 0.65).toFixed(3)})`);
        grad.addColorStop(1, 'rgba(220, 240, 255, 0)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (effect === 'petals') {
      for (const p of particles) {
        p.x += p.vx + Math.sin(animTime * 1.4 + p.rot) * 0.45;
        p.y += p.vy;
        p.rot += p.vrot;
        if (p.y > h + 20) { p.y = -20; p.x = Math.random() * w; }
        if (p.x > w + 20) p.x = -20;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.ellipse(0, 0, p.size, p.size * 0.55, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    } else if (effect === 'aurora') {
      for (let i = 0; i < 3; i++) {
        const cx = w * (0.25 + 0.25 * i) + Math.sin(animTime * 0.7 + i * 2) * 180;
        const cy = h * (0.3 + 0.18 * i) + Math.cos(animTime * 0.6 + i) * 90;
        const rad = Math.max(w, h) * 0.34;
        const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, rad);
        const colors = ['rgba(167,139,250,0.16)', 'rgba(56,189,248,0.14)', 'rgba(255,159,128,0.15)'];
        g.addColorStop(0, colors[i]);
        g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, w, h);
      }
    }

    requestAnimationFrame(renderAmbientLoop);
  }

  function updateEffectButton() {
    const info = EFFECTS.find((e) => e.id === state.effect) || EFFECTS[0];
    document.getElementById('effect-label').textContent = info.label;
  }

  // -------------------- Bind Events --------------------
  function bindUI() {
    // Theme dots
    document.querySelectorAll('.theme-dot').forEach((dot) => {
      dot.addEventListener('click', () => {
        applyTheme(dot.dataset.theme);
        scheduleSave();
      });
    });

    // Mood cycle
    document.getElementById('mood-btn').addEventListener('click', () => {
      const idx = MOODS.indexOf(state.mood);
      state.mood = MOODS[(idx + 1) % MOODS.length];
      renderMood();
      scheduleSave();
    });

    // Effect cycle
    document.getElementById('effect-btn').addEventListener('click', () => {
      const idx = EFFECTS.findIndex((e) => e.id === state.effect);
      state.effect = EFFECTS[(idx + 1) % EFFECTS.length].id;
      updateEffectButton();
      initParticles();
      scheduleSave();
    });

    // Next wallpaper & mode cycle
    document.getElementById('next-wp-btn').addEventListener('click', nextWallpaper);
    const modeBtn = document.getElementById('wp-mode-btn');
    if (modeBtn) modeBtn.addEventListener('click', cycleWallpaperMode);

    // Weather refresh button
    const refreshWeatherBtn = document.getElementById('refresh-weather-btn');
    if (refreshWeatherBtn) {
      refreshWeatherBtn.addEventListener('click', () => loadWeather(true));
    }

    // Live Indonesia News tabs & refresh
    document.querySelectorAll('.news-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        loadNews(tab.dataset.cat, false);
      });
    });
    document.getElementById('refresh-news-btn').addEventListener('click', () => {
      loadNews(currentNewsCat, true);
    });

    // Zen / Peek Wallpaper mode
    document.getElementById('zen-btn').addEventListener('click', () => {
      document.body.classList.toggle('zen-mode');
    });

    // Calendar nav
    document.getElementById('cal-prev').addEventListener('click', () => {
      calViewMonth -= 1;
      if (calViewMonth < 0) { calViewMonth = 11; calViewYear -= 1; }
      renderCalendar();
    });
    document.getElementById('cal-next').addEventListener('click', () => {
      calViewMonth += 1;
      if (calViewMonth > 11) { calViewMonth = 0; calViewYear += 1; }
      renderCalendar();
    });
    document.getElementById('cal-today').addEventListener('click', () => {
      const now = new Date();
      calViewYear = now.getFullYear();
      calViewMonth = now.getMonth();
      selectedDateKey = dateKey(now);
      renderCalendar();
    });

    // Normalize 24-hour HH:MM input cleanly (zero AM/PM)
    function normalize24hTime(raw) {
      const digits = String(raw || '').replace(/\D/g, '');
      if (digits.length === 0) return '09:00';
      let hh = 9, mm = 0;
      if (digits.length <= 2) {
        hh = parseInt(digits, 10);
      } else if (digits.length === 3) {
        hh = parseInt(digits.slice(0, 1), 10);
        mm = parseInt(digits.slice(1, 3), 10);
      } else {
        hh = parseInt(digits.slice(0, 2), 10);
        mm = parseInt(digits.slice(2, 4), 10);
      }
      hh = Math.max(0, Math.min(23, isNaN(hh) ? 9 : hh));
      mm = Math.max(0, Math.min(59, isNaN(mm) ? 0 : mm));
      return `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
    }

    const agendaTimeInput = document.getElementById('agenda-time');
    const tpPopover = document.getElementById('time-picker-popover');
    const tpHours = document.getElementById('tp-hours');
    const tpMins = document.getElementById('tp-mins');

    function syncTimePickerActive() {
      if (!agendaTimeInput || !tpHours || !tpMins) return;
      const clean = normalize24hTime(agendaTimeInput.value);
      const [curH, curM] = clean.split(':');
      tpHours.querySelectorAll('.tp-opt').forEach((b) => {
        b.classList.toggle('active', b.dataset.val === curH);
      });
      tpMins.querySelectorAll('.tp-opt').forEach((b) => {
        b.classList.toggle('active', b.dataset.val === curM);
      });
    }

    if (agendaTimeInput && tpPopover && tpHours && tpMins) {
      for (let h = 0; h < 24; h++) {
        const val = String(h).padStart(2, '0');
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'tp-opt';
        btn.dataset.val = val;
        btn.textContent = val;
        btn.addEventListener('click', () => {
          const [, m] = normalize24hTime(agendaTimeInput.value).split(':');
          agendaTimeInput.value = `${val}:${m}`;
          syncTimePickerActive();
        });
        tpHours.appendChild(btn);
      }
      for (let m = 0; m < 60; m += 5) {
        const val = String(m).padStart(2, '0');
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'tp-opt';
        btn.dataset.val = val;
        btn.textContent = val;
        btn.addEventListener('click', () => {
          const [h] = normalize24hTime(agendaTimeInput.value).split(':');
          agendaTimeInput.value = `${h}:${val}`;
          syncTimePickerActive();
          tpPopover.classList.add('hidden');
        });
        tpMins.appendChild(btn);
      }

      agendaTimeInput.addEventListener('click', (e) => {
        e.stopPropagation();
        tpPopover.classList.remove('hidden');
        syncTimePickerActive();
        const activeH = tpHours.querySelector('.tp-opt.active');
        if (activeH) activeH.scrollIntoView({ block: 'center' });
      });

      agendaTimeInput.addEventListener('blur', () => {
        agendaTimeInput.value = normalize24hTime(agendaTimeInput.value);
      });

      document.addEventListener('click', (e) => {
        if (!tpPopover.contains(e.target) && e.target !== agendaTimeInput) {
          tpPopover.classList.add('hidden');
        }
      });
    }

    // Add agenda event
    document.getElementById('agenda-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = document.getElementById('agenda-input');
      const timeInput = document.getElementById('agenda-time');
      const title = input.value.trim();
      if (!title) return;
      const cleanTime = normalize24hTime(timeInput.value);
      timeInput.value = cleanTime;
      if (!state.events[selectedDateKey]) state.events[selectedDateKey] = [];
      state.events[selectedDateKey].push({
        id: `ev-${Date.now()}`,
        time: cleanTime,
        title,
      });
      input.value = '';
      scheduleSave();
      renderCalendar();
    });

    // Weekly checklist week navigation, card swap, day tabs, carry-over & add todo
    document.getElementById('swap-right-col-btn').addEventListener('click', () => {
      state.rightColSwapped = !state.rightColSwapped;
      applyGlassVisuals();
      scheduleSave();
    });
    document.getElementById('week-prev').addEventListener('click', () => {
      weekOffset -= 1;
      renderTodos();
    });
    document.getElementById('week-next').addEventListener('click', () => {
      weekOffset += 1;
      renderTodos();
    });
    document.getElementById('week-current').addEventListener('click', () => {
      weekOffset = 0;
      renderTodos();
    });
    document.getElementById('carry-over-btn').addEventListener('click', () => {
      const srcKey = getWeekKey(weekOffset);
      const targetOffset = weekOffset < 0 ? 0 : weekOffset + 1;
      const dstKey = getWeekKey(targetOffset);
      const src = state.weeklyTodos[srcKey] || [];
      if (!Array.isArray(state.weeklyTodos[dstKey])) state.weeklyTodos[dstKey] = [];
      const existingTexts = new Set(state.weeklyTodos[dstKey].map((t) => t.text));
      const toMove = src.filter((t) => !t.done);
      toMove.forEach((t) => {
        if (!existingTexts.has(t.text)) {
          state.weeklyTodos[dstKey].push({
            id: `todo-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            text: t.text,
            day: 'Sen',
            done: false,
          });
        }
      });
      // Keep only completed tasks in the source week so nothing is duplicated
      state.weeklyTodos[srcKey] = src.filter((t) => t.done);
      weekOffset = targetOffset;
      selectedWeekDay = 'all';
      scheduleSave();
      renderTodos();
    });
    document.querySelectorAll('.week-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        selectedWeekDay = tab.dataset.day;
        renderTodos();
      });
    });
    document.getElementById('todo-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = document.getElementById('todo-input');
      const text = input.value.trim();
      if (!text) return;
      const day = selectedWeekDay === 'all' ? 'Week' : selectedWeekDay;
      const list = getActiveWeekTodos();
      list.push({ id: `todo-${Date.now()}`, text, day, done: false });
      input.value = '';
      scheduleSave();
      renderTodos();
    });
    document.getElementById('clear-done-btn').addEventListener('click', () => {
      const key = getWeekKey(weekOffset);
      state.weeklyTodos[key] = getActiveWeekTodos().filter((t) => !t.done);
      scheduleSave();
      renderTodos();
    });

    // Settings popover
    const popover = document.getElementById('settings-popover');
    const togglePopover = () => popover.classList.toggle('hidden');
    document.getElementById('settings-btn').addEventListener('click', togglePopover);
    document.getElementById('greeting-pill').addEventListener('click', () => {
      popover.classList.remove('hidden');
      document.getElementById('setting-name').focus();
    });
    document.getElementById('close-settings-btn').addEventListener('click', () => popover.classList.add('hidden'));

    document.getElementById('setting-name').addEventListener('input', (e) => {
      state.userName = e.target.value || 'Bestie';
      updateClock();
      scheduleSave();
    });

    document.getElementById('setting-card-opacity').addEventListener('input', (e) => {
      state.cardOpacity = Number(e.target.value);
      document.getElementById('setting-card-opacity-val').textContent = `${state.cardOpacity}%`;
      applyGlassVisuals();
      scheduleSave();
    });

    document.getElementById('setting-card-blur').addEventListener('input', (e) => {
      state.cardBlur = Number(e.target.value);
      document.getElementById('setting-card-blur-val').textContent = `${state.cardBlur}px`;
      applyGlassVisuals();
      scheduleSave();
    });

    document.getElementById('setting-dim').addEventListener('input', (e) => {
      state.dimLevel = Number(e.target.value);
      document.getElementById('setting-dim-val').textContent = `${state.dimLevel}%`;
      applyWallpaperVisuals();
      scheduleSave();
    });

    document.getElementById('setting-blur').addEventListener('input', (e) => {
      state.blurLevel = Number(e.target.value);
      document.getElementById('setting-blur-val').textContent = `${state.blurLevel}px`;
      applyWallpaperVisuals();
      scheduleSave();
    });

    document.getElementById('setting-kenburns').addEventListener('change', (e) => {
      state.kenBurns = e.target.checked;
      applyWallpaperVisuals();
      scheduleSave();
    });

    document.getElementById('setting-meeting-notify').addEventListener('change', (e) => {
      state.meetingNotify = e.target.checked;
      scheduleSave();
    });

    document.getElementById('meeting-alert-dismiss').addEventListener('click', dismissMeetingAlert);

    document.getElementById('test-notify-btn').addEventListener('click', () => {
      const sample = (gcalStatus.upcoming && gcalStatus.upcoming[0]) || {
        time: '09:00',
        title: 'Tes Pengingat Meeting Google Calendar',
        meetLink: '',
      };
      showMeetingAlert(sample, Date.now() + 60000);
      fetch('/api/notify/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: '🔔 Meeting 1 Menit Lagi!',
          eventTitle: sample.title || 'Tes Pengingat Meeting Google Calendar',
          time: sample.time || '09:00',
          meetLink: sample.meetLink || '',
          message: `${sample.time || '09:00'} — ${sample.title}`,
        }),
      }).catch(() => {});
    });

    // Upload custom wallpaper
    document.getElementById('upload-wp-input').addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = async () => {
        try {
          const res = await fetch('/api/wallpaper/upload', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: file.name, data: reader.result }),
          });
          const json = await res.json();
          if (json.ok && json.wallpaper) {
            crossfadeWallpaper(json.wallpaper.url, json.wallpaper.title, json.wallpaper.mediaType || 'image');
          }
        } catch {}
      };
      reader.readAsDataURL(file);
      e.target.value = '';
    });

    document.getElementById('open-wp-folder-btn').addEventListener('click', () => {
      fetch('/api/open-wallpapers-folder', { method: 'POST' }).catch(() => {});
    });

    // Google Calendar Sync controls
    document.getElementById('gcal-status-btn').addEventListener('click', () => {
      if (gcalStatus.configured) {
        loadGoogleCalendar(true);
      } else {
        document.getElementById('settings-popover').classList.remove('hidden');
        document.getElementById('setting-gcal-urls').focus();
      }
    });

    document.getElementById('sync-gcal-btn').addEventListener('click', async () => {
      const raw = document.getElementById('setting-gcal-urls').value || '';
      const urls = raw
        .split(/\r?\n/)
        .map((s) => s.trim())
        .filter((s) => s.length > 0);
      state.gcalUrls = urls;
      try {
        await fetch('/api/state', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(state),
        });
      } catch {}
      await loadGoogleCalendar(true);
    });

    window.addEventListener('resize', resizeCanvas);
  }

  function applyGlassVisuals() {
    const root = document.documentElement;
    const cardAlpha = Math.max(0, Math.min(100, Number(state.cardOpacity ?? 34))) / 100;
    const pillAlpha = Math.min(0.85, cardAlpha + 0.1);
    const cardBlur = Math.max(0, Math.min(30, Number(state.cardBlur ?? 18)));

    root.style.setProperty('--card-alpha', cardAlpha.toFixed(2));
    root.style.setProperty('--pill-alpha', pillAlpha.toFixed(2));
    root.style.setProperty('--card-blur', `${cardBlur}px`);

    const colRight = document.getElementById('col-right');
    if (colRight) colRight.classList.toggle('swapped', !!state.rightColSwapped);
  }

  // -------------------- Indonesian Live FM Radio Player --------------------
  const radioAudio = document.getElementById('radio-audio');
  let radioPlaying = false;
  let radioMuted = false;

  function getCurrentRadioStation() {
    const id = state.radioStationId || 'delta';
    return RADIO_STATIONS.find((s) => s.id === id) || RADIO_STATIONS[0];
  }

  function renderRadioUI(statusText = null) {
    const st = getCurrentRadioStation();
    const dock = document.getElementById('radio-dock');
    const nameEl = document.getElementById('radio-station-name');
    const freqEl = document.getElementById('radio-station-freq');
    const statusEl = document.getElementById('radio-status');
    const playBtn = document.getElementById('radio-play-btn');
    const muteBtn = document.getElementById('radio-mute-btn');
    if (!dock) return;

    nameEl.textContent = st.name;
    freqEl.textContent = st.freq;
    statusEl.textContent = statusText || (radioPlaying ? '● Live On Air' : st.tag);
    playBtn.textContent = radioPlaying ? '⏸' : '▶';
    dock.classList.toggle('playing', radioPlaying);
    muteBtn.textContent = radioMuted || radioAudio.volume === 0 ? '🔇' : '🔊';

    document.querySelectorAll('.radio-station-item').forEach((el) => {
      el.classList.toggle('active', el.dataset.id === st.id);
    });
  }

  function renderRadioStationList() {
    const list = document.getElementById('radio-station-list');
    if (!list) return;
    const curId = getCurrentRadioStation().id;
    list.innerHTML = '';
    RADIO_STATIONS.forEach((st) => {
      const btn = document.createElement('button');
      btn.className = `radio-station-item ${st.id === curId ? 'active' : ''}`;
      btn.dataset.id = st.id;
      btn.innerHTML = `
        <div class="radio-st-left">
          <span class="radio-st-title">${escapeHtml(st.name)}</span>
          <span class="radio-st-tag">${escapeHtml(st.tag)}</span>
        </div>
        <span class="radio-freq">${escapeHtml(st.freq)}</span>
      `;
      btn.addEventListener('click', () => {
        selectRadioStation(st.id, true);
        document.getElementById('radio-station-popover').classList.add('hidden');
      });
      list.appendChild(btn);
    });
  }

  function selectRadioStation(id, autoPlay = radioPlaying) {
    state.radioStationId = id;
    scheduleSave();
    if (autoPlay) {
      playRadio();
    } else {
      renderRadioUI();
    }
  }

  function playRadio() {
    const st = getCurrentRadioStation();
    radioPlaying = true;
    renderRadioUI('Menghubungkan...');
    radioAudio.pause();
    radioAudio.src = st.url;
    radioAudio.volume = radioMuted ? 0 : Math.max(0, Math.min(1, Number(state.radioVolume ?? 70) / 100));
    radioAudio.play().then(() => {
      renderRadioUI('● Live On Air');
    }).catch(() => {
      radioPlaying = false;
      renderRadioUI('Gagal konek — coba stasiun lain');
    });
  }

  function stopRadio() {
    radioPlaying = false;
    radioAudio.pause();
    radioAudio.removeAttribute('src');
    radioAudio.load();
    renderRadioUI();
  }

  function toggleRadioPlay() {
    if (radioPlaying) stopRadio();
    else playRadio();
  }

  function stepRadioStation(delta) {
    const cur = getCurrentRadioStation();
    const idx = RADIO_STATIONS.findIndex((s) => s.id === cur.id);
    const next = RADIO_STATIONS[(idx + delta + RADIO_STATIONS.length) % RADIO_STATIONS.length];
    selectRadioStation(next.id, radioPlaying);
  }

  function bindRadioUI() {
    const playBtn = document.getElementById('radio-play-btn');
    if (!playBtn) return;
    playBtn.addEventListener('click', toggleRadioPlay);
    document.getElementById('radio-prev-btn').addEventListener('click', () => stepRadioStation(-1));
    document.getElementById('radio-next-btn').addEventListener('click', () => stepRadioStation(1));

    const pop = document.getElementById('radio-station-popover');
    document.getElementById('radio-list-btn').addEventListener('click', () => {
      pop.classList.toggle('hidden');
    });
    document.getElementById('close-radio-pop-btn').addEventListener('click', () => {
      pop.classList.add('hidden');
    });

    const volSlider = document.getElementById('radio-volume');
    volSlider.value = state.radioVolume ?? 70;
    radioAudio.volume = Math.max(0, Math.min(1, Number(state.radioVolume ?? 70) / 100));

    volSlider.addEventListener('input', (e) => {
      state.radioVolume = Number(e.target.value);
      radioMuted = state.radioVolume === 0;
      radioAudio.volume = state.radioVolume / 100;
      renderRadioUI(radioPlaying ? '● Live On Air' : null);
      scheduleSave();
    });

    document.getElementById('radio-mute-btn').addEventListener('click', () => {
      radioMuted = !radioMuted;
      radioAudio.volume = radioMuted ? 0 : Math.max(0.05, Number(state.radioVolume ?? 70) / 100);
      renderRadioUI(radioPlaying ? '● Live On Air' : null);
    });

    radioAudio.addEventListener('playing', () => {
      if (radioPlaying) renderRadioUI('● Live On Air');
    });
    radioAudio.addEventListener('waiting', () => {
      if (radioPlaying) renderRadioUI('Buffering...');
    });
    radioAudio.addEventListener('error', () => {
      if (radioPlaying) {
        radioPlaying = false;
        renderRadioUI('Stream terputus — klik ▶ lagi');
      }
    });

    renderRadioStationList();
    renderRadioUI();
  }

  // -------------------- Local AI Meeting Recorder & Summary --------------------
  let meetMode = 'online';
  let selectedMeetId = null;
  let lastSeenMeetState = 'idle';
  let meetPollTimer = null;
  let meetTitleAutoFilled = false;

  function parseHHMM(str) {
    if (!str || typeof str !== 'string') return null;
    const m = str.trim().match(/^(\d{1,2}):(\d{2})$/);
    if (!m) return null;
    const hh = parseInt(m[1], 10);
    const mm = parseInt(m[2], 10);
    if (hh < 0 || hh > 23 || mm < 0 || mm > 59) return null;
    return hh * 60 + mm;
  }

  function getSuggestedOnlineMeetingTitle() {
    const now = new Date();
    const todayKey = dateKey(now);
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const allEvs = [
      ...(gcalEventsByDate[todayKey] || []),
      ...(state.events[todayKey] || []),
    ].filter((e) => e && !e.allDay && !e.isHoliday && (e.title || '').trim());

    const parsed = allEvs
      .map((e) => {
        const startMin = parseHHMM(e.time);
        if (startMin === null) return null;
        const parsedEnd = parseHHMM(e.endTime);
        const endMin = parsedEnd !== null && parsedEnd > startMin ? parsedEnd : startMin + 60;
        return { ev: e, startMin, endMin, hasLink: Boolean((e.meetLink || '').trim()) };
      })
      .filter(Boolean);

    if (parsed.length === 0) return '';

    // 1. Currently ongoing or starting within 20 min / ended within 15 min
    const active = parsed
      .filter((x) => nowMin >= x.startMin - 20 && nowMin <= x.endMin + 15)
      .sort((a, b) => Number(b.hasLink) - Number(a.hasLink) || Math.abs(a.startMin - nowMin) - Math.abs(b.startMin - nowMin));
    if (active.length > 0) return active[0].ev.title.trim();

    // 2. Nearest upcoming meeting today
    const upcoming = parsed
      .filter((x) => x.startMin > nowMin)
      .sort((a, b) => a.startMin - b.startMin || Number(b.hasLink) - Number(a.hasLink));
    if (upcoming.length > 0) return upcoming[0].ev.title.trim();

    return '';
  }

  function syncMeetTitleForMode() {
    const titleInput = document.getElementById('meet-title-input');
    const partRow = document.getElementById('meet-participants-row');
    if (partRow) {
      partRow.classList.toggle('hidden', meetMode !== 'offline');
    }
    if (!titleInput) return;

    if (meetMode === 'offline') {
      titleInput.placeholder = 'Judul otomatis dari rangkuman AI (kosongkan atau isi manual)...';
      if (meetTitleAutoFilled) {
        titleInput.value = '';
        meetTitleAutoFilled = false;
      }
      return;
    }

    titleInput.placeholder = 'Judul Zoom / GMeet (otomatis dari kalender jika ada)...';
    if (!titleInput.value.trim() || meetTitleAutoFilled) {
      const suggested = getSuggestedOnlineMeetingTitle();
      if (suggested) {
        titleInput.value = suggested;
        meetTitleAutoFilled = true;
      } else if (meetTitleAutoFilled) {
        titleInput.value = '';
        meetTitleAutoFilled = false;
      }
    }
  }

  function fmtDur(sec) {
    const s = Math.max(0, Math.floor(sec || 0));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
  }

  function addActionToWeeklyChecklist(taskText) {
    const text = (taskText || '').trim().slice(0, 90);
    if (!text) return;
    ensureWeeklyTodosMigrated();
    const curKey = getWeekKey(0);
    if (!Array.isArray(state.weeklyTodos[curKey])) state.weeklyTodos[curKey] = [];
    const dow = new Date().getDay();
    const dayMap = { 1: 'Sen', 2: 'Sel', 3: 'Rab', 4: 'Kam', 5: 'Jum' };
    const dayTag = dayMap[dow] || 'Week';
    const exists = state.weeklyTodos[curKey].some((t) => t.text === text);
    if (!exists) {
      state.weeklyTodos[curKey].push({
        id: `todo-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        text,
        day: dayTag,
        done: false,
      });
      weekOffset = 0;
      scheduleSave();
      renderTodos();
    }
  }

  async function loadMeetingList(selectId = null) {
    const listEl = document.getElementById('meet-history-list');
    if (!listEl) return;
    try {
      const res = await fetch('/api/meeting/list');
      const data = await res.json();
      const items = data.items || [];
      if (items.length === 0) {
        listEl.innerHTML = `<div class="agenda-empty">Belum ada rekaman meeting.</div>`;
        return;
      }
      if (selectId) selectedMeetId = selectId;
      else if (!selectedMeetId) selectedMeetId = items[0].id;

      listEl.innerHTML = '';
      items.forEach((it) => {
        const btn = document.createElement('button');
        btn.className = `meet-hist-item ${it.id === selectedMeetId ? 'active' : ''}`;
        const icon = it.mode === 'offline' ? '🏢' : '💻';
        btn.innerHTML = `
          <span class="meet-hist-title">${icon} ${escapeHtml(it.title)}</span>
          <span class="meet-hist-meta">${escapeHtml(it.date)} ${escapeHtml(it.time)} · ${fmtDur(it.duration)} · ${it.actionCount} action</span>
        `;
        btn.addEventListener('click', () => {
          selectedMeetId = it.id;
          loadMeetingList(it.id);
          loadMeetingDetail(it.id);
        });
        listEl.appendChild(btn);
      });

      if (selectedMeetId) {
        await loadMeetingDetail(selectedMeetId);
      }
    } catch {}
  }

  async function loadMeetingDetail(id) {
    const col = document.getElementById('meet-detail-col');
    if (!col || !id) return;
    try {
      const res = await fetch(`/api/meeting/item?id=${encodeURIComponent(id)}`);
      const data = await res.json();
      if (!data.ok || !data.item) return;
      const m = data.item;
      const actions = m.actionItems || [];
      const points = m.keyPoints || [];
      const participants = Array.isArray(m.participants) ? m.participants : [];
      const modeIcon = m.mode === 'offline' ? '🏢' : '💻';

      col.innerHTML = `
        <div class="meet-detail-header">
          <div class="meet-detail-title-row" id="meet-title-view">
            <h3 class="meet-detail-title" id="meet-detail-title-text" title="Klik untuk edit judul">${modeIcon} ${escapeHtml(m.title || 'Meeting Notes')}</h3>
            <button class="chip-toggle" id="meet-edit-title-btn" title="Edit judul meeting secara manual">✏️ Edit Judul</button>
          </div>
          <form class="meet-title-edit-form hidden" id="meet-title-edit-form">
            <input type="text" id="meet-title-edit-input" class="meet-title-input" maxlength="100" value="${escapeHtml(m.title || '')}" placeholder="Masukkan judul meeting..." />
            <button type="submit" class="primary-pill-btn meet-save-title-btn">Simpan</button>
            <button type="button" class="ghost-pill-btn meet-cancel-title-btn" id="meet-cancel-title-btn">Batal</button>
          </form>

          <div class="meet-detail-part-row" id="meet-part-view">
            <div class="meet-detail-part-text" id="meet-detail-part-text" title="Klik untuk edit peserta">
              <span class="meet-part-label">👥 Peserta:</span>
              <span class="meet-part-val">${
                participants.length
                  ? escapeHtml(participants.join(', '))
                  : '<span class="meet-part-empty">Belum diisi (klik untuk isi manual)</span>'
              }</span>
            </div>
            <button class="chip-toggle" id="meet-edit-part-btn" title="Edit daftar peserta meeting">✏️ Edit Peserta</button>
          </div>
          <form class="meet-title-edit-form hidden" id="meet-part-edit-form">
            <input type="text" id="meet-part-edit-input" class="meet-title-input" maxlength="240" value="${escapeHtml(participants.join(', '))}" placeholder="Pisahkan nama peserta dengan koma (mis. Pak Aris, Mas Bayu)..." />
            <button type="submit" class="primary-pill-btn meet-save-title-btn">Simpan</button>
            <button type="button" class="ghost-pill-btn meet-cancel-title-btn" id="meet-cancel-part-btn">Batal</button>
          </form>

          <div class="meet-title-feedback hidden" id="meet-title-feedback"></div>
        </div>

        <div class="meet-section">
          <div class="meet-section-head">
            <span class="micro-tag">RINGKASAN (SUMMARY)</span>
            <div class="cal-nav">
              <button class="chip-toggle" id="meet-regen-btn" title="Buat ulang Summary, Poin Penting & Action Items memakai AI Engine yang dipilih">🔄 Buat Ulang MoM</button>
              <button class="chip-toggle" id="meet-open-docx-btn" title="Buka dokumen Minutes of Meeting di Microsoft Word">📄 Buka Word (.docx)</button>
              <span class="count-pill">${escapeHtml(m.date)} · ${fmtDur(m.duration)}${m.model ? ` · ${escapeHtml(m.model)}` : ''}</span>
            </div>
          </div>
          <div class="meet-summary-text">${escapeHtml(m.summary || '-')}</div>
        </div>

        <div class="meet-section">
          <div class="meet-section-head">
            <span class="micro-tag">POIN PENTING & KEPUTUSAN</span>
          </div>
          ${
            points.length
              ? `<ul class="meet-points-list">${points.map((p) => `<li>${escapeHtml(p)}</li>`).join('')}</ul>`
              : `<div class="agenda-empty">Tidak ada poin khusus.</div>`
          }
        </div>

        <div class="meet-section">
          <div class="meet-section-head">
            <span class="micro-tag">TAKE ACTION (${actions.length})</span>
            ${
              actions.length
                ? `<button class="chip-toggle" id="push-all-actions-btn">➕ Semua ke Weekly Checklist</button>`
                : ''
            }
          </div>
          <div id="meet-actions-container"></div>
        </div>

        <div class="meet-section">
          <div class="meet-section-head">
            <span class="micro-tag">TRANSKRIP LENGKAP</span>
            <button class="text-mini-btn" id="meet-del-btn" title="Hapus notulen & rekaman ini">Hapus</button>
          </div>
          <pre class="meet-transcript-pre">${escapeHtml(m.transcript || '(Kosong)')}</pre>
        </div>
      `;

      const actWrap = col.querySelector('#meet-actions-container');
      if (actions.length === 0) {
        actWrap.innerHTML = `<div class="agenda-empty">Belum ada action item terdeteksi.</div>`;
      } else {
        actions.forEach((a) => {
          const row = document.createElement('div');
          row.className = 'meet-action-row';
          const metaBits = [];
          if (a.pic && a.pic !== '-') metaBits.push(`PIC: ${a.pic}`);
          if (a.deadline && a.deadline !== '-') metaBits.push(`Target: ${a.deadline}`);
          row.innerHTML = `
            <div>
              <div>${escapeHtml(a.task)}</div>
              ${metaBits.length ? `<div class="meet-action-meta">${escapeHtml(metaBits.join(' · '))}</div>` : ''}
            </div>
            <button class="chip-toggle" title="Tambahkan ke Weekly Checklist">➕ Checklist</button>
          `;
          const btn = row.querySelector('button');
          btn.addEventListener('click', () => {
            addActionToWeeklyChecklist(a.task);
            btn.textContent = '✓ Masuk';
            btn.disabled = true;
          });
          actWrap.appendChild(row);
        });
      }

      const pushAll = col.querySelector('#push-all-actions-btn');
      if (pushAll) {
        pushAll.addEventListener('click', () => {
          actions.forEach((a) => addActionToWeeklyChecklist(a.task));
          pushAll.textContent = '✓ Semua Masuk Checklist!';
          pushAll.disabled = true;
        });
      }

      const titleView = col.querySelector('#meet-title-view');
      const titleText = col.querySelector('#meet-detail-title-text');
      const editTitleBtn = col.querySelector('#meet-edit-title-btn');
      const editForm = col.querySelector('#meet-title-edit-form');
      const editInput = col.querySelector('#meet-title-edit-input');
      const cancelEditBtn = col.querySelector('#meet-cancel-title-btn');
      const feedbackEl = col.querySelector('#meet-title-feedback');

      const openTitleEditor = () => {
        if (!titleView || !editForm || !editInput) return;
        titleView.classList.add('hidden');
        editForm.classList.remove('hidden');
        if (feedbackEl) feedbackEl.classList.add('hidden');
        editInput.value = m.title || '';
        editInput.focus();
        editInput.select();
      };

      const closeTitleEditor = () => {
        if (!titleView || !editForm) return;
        editForm.classList.add('hidden');
        titleView.classList.remove('hidden');
      };

      if (editTitleBtn) editTitleBtn.addEventListener('click', openTitleEditor);
      if (titleText) titleText.addEventListener('click', openTitleEditor);
      if (cancelEditBtn) cancelEditBtn.addEventListener('click', closeTitleEditor);
      if (editInput) {
        editInput.addEventListener('keydown', (e) => {
          if (e.key === 'Escape') closeTitleEditor();
        });
      }
      if (editForm) {
        editForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          const newTitle = (editInput.value || '').trim();
          if (!newTitle) return;
          const saveBtn = editForm.querySelector('.meet-save-title-btn');
          if (saveBtn) {
            saveBtn.disabled = true;
            saveBtn.textContent = 'Menyimpan...';
          }
          try {
            const resp = await fetch('/api/meeting/rename', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ id: m.id, title: newTitle }),
            });
            const rdata = await resp.json();
            if (!rdata.ok || !rdata.item) {
              if (feedbackEl) {
                feedbackEl.textContent = rdata.error || 'Gagal mengganti judul meeting.';
                feedbackEl.classList.remove('hidden');
              }
              if (saveBtn) {
                saveBtn.disabled = false;
                saveBtn.textContent = 'Simpan';
              }
              return;
            }
            selectedMeetId = rdata.item.id;
            await loadMeetingList(rdata.item.id);
            if (rdata.warning) {
              const fb = document.querySelector('#meet-title-feedback');
              if (fb) {
                fb.textContent = rdata.warning;
                fb.classList.remove('hidden');
              }
            }
          } catch {
            if (feedbackEl) {
              feedbackEl.textContent = 'Gagal menghubungi server untuk mengubah judul.';
              feedbackEl.classList.remove('hidden');
            }
            if (saveBtn) {
              saveBtn.disabled = false;
              saveBtn.textContent = 'Simpan';
            }
          }
        });
      }

      const partView = col.querySelector('#meet-part-view');
      const partText = col.querySelector('#meet-detail-part-text');
      const editPartBtn = col.querySelector('#meet-edit-part-btn');
      const partForm = col.querySelector('#meet-part-edit-form');
      const partInput = col.querySelector('#meet-part-edit-input');
      const cancelPartBtn = col.querySelector('#meet-cancel-part-btn');

      const openPartEditor = () => {
        if (!partView || !partForm || !partInput) return;
        partView.classList.add('hidden');
        partForm.classList.remove('hidden');
        if (feedbackEl) feedbackEl.classList.add('hidden');
        partInput.value = participants.join(', ');
        partInput.focus();
        partInput.select();
      };

      const closePartEditor = () => {
        if (!partView || !partForm) return;
        partForm.classList.add('hidden');
        partView.classList.remove('hidden');
      };

      if (editPartBtn) editPartBtn.addEventListener('click', openPartEditor);
      if (partText) partText.addEventListener('click', openPartEditor);
      if (cancelPartBtn) cancelPartBtn.addEventListener('click', closePartEditor);
      if (partInput) {
        partInput.addEventListener('keydown', (e) => {
          if (e.key === 'Escape') closePartEditor();
        });
      }
      if (partForm) {
        partForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          const saveBtn = partForm.querySelector('.meet-save-title-btn');
          if (saveBtn) {
            saveBtn.disabled = true;
            saveBtn.textContent = 'Menyimpan...';
          }
          try {
            const resp = await fetch('/api/meeting/participants', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ id: m.id, participants: partInput.value || '' }),
            });
            const rdata = await resp.json();
            if (!rdata.ok || !rdata.item) {
              if (feedbackEl) {
                feedbackEl.textContent = rdata.error || 'Gagal memperbarui peserta meeting.';
                feedbackEl.classList.remove('hidden');
              }
              if (saveBtn) {
                saveBtn.disabled = false;
                saveBtn.textContent = 'Simpan';
              }
              return;
            }
            await loadMeetingDetail(rdata.item.id);
            if (rdata.warning) {
              const fb = document.querySelector('#meet-title-feedback');
              if (fb) {
                fb.textContent = rdata.warning;
                fb.classList.remove('hidden');
              }
            }
          } catch {
            if (feedbackEl) {
              feedbackEl.textContent = 'Gagal menghubungi server untuk mengubah peserta.';
              feedbackEl.classList.remove('hidden');
            }
            if (saveBtn) {
              saveBtn.disabled = false;
              saveBtn.textContent = 'Simpan';
            }
          }
        });
      }

      const regenBtn = col.querySelector('#meet-regen-btn');
      if (regenBtn) {
        regenBtn.addEventListener('click', async () => {
          const prov = state.meetingAiProvider === 'gemini' ? 'gemini' : 'ollama';
          const aiModel = prov === 'gemini'
            ? (state.meetingGeminiModel || 'gemini-2.5-flash')
            : (state.meetingOllamaModel || '');
          const geminiKeyInput = document.getElementById('meet-gemini-key-input');
          const geminiApiKey = geminiKeyInput ? geminiKeyInput.value.trim() : (state.meetingGeminiApiKey || '');
          regenBtn.disabled = true;
          regenBtn.textContent = prov === 'gemini' ? '⏳ Gemini...' : '⏳ Ollama...';
          if (feedbackEl) feedbackEl.classList.add('hidden');
          try {
            const resp = await fetch('/api/meeting/regenerate', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                id: m.id,
                aiProvider: prov,
                aiModel,
                geminiApiKey,
              }),
            });
            const rdata = await resp.json();
            if (!rdata.ok) {
              if (feedbackEl) {
                feedbackEl.textContent = rdata.error || 'Gagal membuat ulang MoM.';
                feedbackEl.classList.remove('hidden');
              }
              regenBtn.disabled = false;
              regenBtn.textContent = '🔄 Buat Ulang MoM';
              return;
            }
            await loadMeetingList(m.id);
            if (rdata.warning) {
              const fb = document.querySelector('#meet-title-feedback');
              if (fb) {
                fb.textContent = rdata.warning;
                fb.classList.remove('hidden');
              }
            }
          } catch {
            if (feedbackEl) {
              feedbackEl.textContent = 'Gagal menghubungi server untuk membuat ulang MoM.';
              feedbackEl.classList.remove('hidden');
            }
            regenBtn.disabled = false;
            regenBtn.textContent = '🔄 Buat Ulang MoM';
          }
        });
      }

      const openDocxBtn = col.querySelector('#meet-open-docx-btn');
      if (openDocxBtn) {
        openDocxBtn.addEventListener('click', () => {
          fetch('/api/meeting/open-docx', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: m.id }),
          }).catch(() => {});
        });
      }

      const delBtn = col.querySelector('#meet-del-btn');
      if (delBtn) {
        delBtn.addEventListener('click', async () => {
          await fetch('/api/meeting/delete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: m.id }),
          }).catch(() => {});
          selectedMeetId = null;
          col.innerHTML = `<div class="agenda-empty">Catatan rapat dihapus.</div>`;
          loadMeetingList();
        });
      }
    } catch {}
  }

  async function pollMeetingStatus() {
    try {
      const res = await fetch('/api/meeting/status');
      const st = await res.json();
      const pill = document.getElementById('meet-ai-btn');
      const pillLbl = document.getElementById('meet-ai-pill-label');
      const recBtn = document.getElementById('meet-toggle-rec-btn');
      const statusTxt = document.getElementById('meet-status-text');
      const timerEl = document.getElementById('meet-timer');
      const meterEl = document.getElementById('meet-level-bar');
      if (!pill) return;

      const isRec = st.state === 'recording';
      const isProc = st.state === 'transcribing' || st.state === 'summarizing';

      pill.classList.toggle('recording', isRec);
      pill.classList.toggle('processing', isProc);
      if (isRec) pillLbl.textContent = `REC ${fmtDur(st.elapsed)}`;
      else if (isProc) pillLbl.textContent = '🤖 Merangkum...';
      else pillLbl.textContent = '🎙️ Meet AI';

      if (recBtn) {
        recBtn.classList.toggle('is-recording', isRec);
        recBtn.disabled = isProc;
        if (isRec) recBtn.textContent = '⏹️ Stop & Buat Summary AI';
        else if (isProc) recBtn.textContent = '⏳ AI Memproses...';
        else recBtn.textContent = '🎙️ Mulai Rekam';
      }

      if (statusTxt && (!statusTxt.dataset.manualErr || isRec || isProc)) {
        delete statusTxt.dataset.manualErr;
        statusTxt.textContent = st.message || 'Siap merekam meeting';
      }
      if (typeof st.geminiConfigured === 'boolean' && st.geminiConfigured !== meetGeminiEnvConfigured) {
        meetGeminiEnvConfigured = st.geminiConfigured;
        syncMeetAiUI();
      }
      if (timerEl) timerEl.textContent = fmtDur(st.elapsed);
      if (meterEl) meterEl.style.width = isRec ? `${Math.round((st.level || 0) * 100)}%` : '0%';

      if (lastSeenMeetState !== 'done' && st.state === 'done' && st.lastMeetingId) {
        const titleInput = document.getElementById('meet-title-input');
        if (titleInput) {
          titleInput.value = '';
          meetTitleAutoFilled = false;
        }
        const partInput = document.getElementById('meet-participants-input');
        if (partInput) partInput.value = '';
        loadMeetingList(st.lastMeetingId);
      }
      lastSeenMeetState = st.state;
    } catch {}
  }

  let meetGeminiEnvConfigured = false;

  function setMeetCfgStatus(el, text, kind = '') {
    if (!el) return;
    el.textContent = text;
    el.classList.remove('ok', 'err');
    if (kind) el.classList.add(kind);
  }

  function ensureSelectOption(selectEl, val, label = null) {
    if (!selectEl || !val) return;
    const exists = Array.from(selectEl.options).some((opt) => opt.value === val);
    if (!exists) {
      const opt = document.createElement('option');
      opt.value = val;
      opt.textContent = label || val;
      selectEl.appendChild(opt);
    }
  }

  function syncMeetAiUI() {
    const provider = state.meetingAiProvider === 'gemini' ? 'gemini' : 'ollama';
    const subEl = document.getElementById('meet-ai-sub');
    const badgeEl = document.getElementById('meet-ai-active-badge');
    const cfgOllama = document.getElementById('meet-cfg-ollama');
    const cfgGemini = document.getElementById('meet-cfg-gemini');
    const ollamaSel = document.getElementById('meet-ollama-model-select');
    const geminiKeyInp = document.getElementById('meet-gemini-key-input');
    const geminiSel = document.getElementById('meet-gemini-model-select');

    document.querySelectorAll('.meet-provider-tab').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.provider === provider);
    });

    if (cfgOllama) cfgOllama.classList.toggle('hidden', provider !== 'ollama');
    if (cfgGemini) cfgGemini.classList.toggle('hidden', provider !== 'gemini');

    if (ollamaSel && state.meetingOllamaModel) {
      ensureSelectOption(ollamaSel, state.meetingOllamaModel);
      ollamaSel.value = state.meetingOllamaModel;
    } else if (ollamaSel) {
      ollamaSel.value = '';
    }

    if (geminiKeyInp && document.activeElement !== geminiKeyInp) {
      geminiKeyInp.value = state.meetingGeminiApiKey || '';
    }
    const gemModel = state.meetingGeminiModel || 'gemini-2.5-flash';
    if (geminiSel) {
      ensureSelectOption(geminiSel, gemModel);
      geminiSel.value = gemModel;
    }

    const hasGeminiKey = Boolean((state.meetingGeminiApiKey || '').trim() || meetGeminiEnvConfigured);
    if (provider === 'gemini') {
      if (subEl) subEl.textContent = `Whisper AI + Gemini Web API (${gemModel}) · Offline / Zoom / GMeet`;
      if (badgeEl) {
        badgeEl.textContent = hasGeminiKey ? gemModel : '⚠️ API Key Kosong';
        badgeEl.classList.toggle('warn', !hasGeminiKey);
      }
    } else {
      const oModel = state.meetingOllamaModel || 'Auto';
      if (subEl) subEl.textContent = `Whisper AI + Ollama Lokal (${oModel}) · Offline / Zoom / GMeet`;
      if (badgeEl) {
        badgeEl.textContent = oModel;
        badgeEl.classList.remove('warn');
      }
    }
  }

  async function saveMeetingAiConfig(patch = {}) {
    Object.assign(state, patch);
    syncMeetAiUI();
    try {
      const res = await fetch('/api/meeting/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          aiProvider: state.meetingAiProvider === 'gemini' ? 'gemini' : 'ollama',
          ollamaModel: state.meetingOllamaModel || '',
          geminiApiKey: state.meetingGeminiApiKey || '',
          geminiModel: state.meetingGeminiModel || 'gemini-2.5-flash',
        }),
      });
      const data = await res.json();
      if (data && data.status && typeof data.status.geminiConfigured === 'boolean') {
        meetGeminiEnvConfigured = data.status.geminiConfigured;
        syncMeetAiUI();
      }
      return data;
    } catch {
      return { ok: false };
    }
  }

  async function fetchOllamaModels() {
    const sel = document.getElementById('meet-ollama-model-select');
    const stEl = document.getElementById('meet-ollama-status');
    setMeetCfgStatus(stEl, 'Memeriksa Ollama lokal...');
    try {
      const res = await fetch('/api/meeting/models', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: 'ollama' }),
      });
      if (!res.ok) {
        setMeetCfgStatus(stEl, `Server HTTP ${res.status} — restart Gen-Z Wallboard jika baru update.`, 'err');
        return;
      }
      const data = await res.json();
      if (sel) {
        const current = state.meetingOllamaModel || '';
        sel.innerHTML = '<option value="">Auto (Terbaik yang tersedia)</option>';
        (data.models || []).forEach((m) => {
          const opt = document.createElement('option');
          opt.value = m;
          opt.textContent = m;
          sel.appendChild(opt);
        });
        if (current) ensureSelectOption(sel, current);
        sel.value = current;
      }
      if (data.ok) {
        const count = (data.models || []).length;
        setMeetCfgStatus(
          stEl,
          count > 0 ? `✓ Ollama aktif (${count} model terpasang).` : 'Ollama aktif, belum ada model terpasang.',
          count > 0 ? 'ok' : ''
        );
      } else {
        setMeetCfgStatus(stEl, data.error || 'Ollama lokal tidak terjangkau.', 'err');
      }
    } catch (err) {
      setMeetCfgStatus(stEl, `Gagal menghubungi server (${err?.message || 'network error'}).`, 'err');
    }
  }

  async function fetchGeminiModels() {
    const sel = document.getElementById('meet-gemini-model-select');
    const keyInp = document.getElementById('meet-gemini-key-input');
    const stEl = document.getElementById('meet-gemini-status');
    const apiKey = keyInp ? keyInp.value.trim() : (state.meetingGeminiApiKey || '');
    setMeetCfgStatus(stEl, 'Menghubungi Gemini API...');
    try {
      const res = await fetch('/api/meeting/models', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: 'gemini', geminiApiKey: apiKey }),
      });
      if (!res.ok) {
        setMeetCfgStatus(stEl, `Server HTTP ${res.status} — restart Gen-Z Wallboard jika baru update.`, 'err');
        return;
      }
      const data = await res.json();
      if (sel && Array.isArray(data.models) && data.models.length > 0) {
        const current = sel.value || state.meetingGeminiModel || 'gemini-2.5-flash';
        sel.innerHTML = '';
        data.models.forEach((m) => {
          const opt = document.createElement('option');
          opt.value = m;
          opt.textContent = m;
          sel.appendChild(opt);
        });
        if (data.models.includes(current)) {
          sel.value = current;
        } else {
          const preferred = data.models.find((m) => m.includes('flash')) || data.models[0];
          sel.value = preferred;
          state.meetingGeminiModel = preferred;
        }
      }
      if (data.ok) {
        setMeetCfgStatus(stEl, `✓ Koneksi Gemini OK (${(data.models || []).length} model tersedia).`, 'ok');
        await saveMeetingAiConfig({
          meetingGeminiApiKey: apiKey,
          meetingGeminiModel: sel ? sel.value : state.meetingGeminiModel,
        });
      } else {
        setMeetCfgStatus(stEl, data.error || 'Gagal memverifikasi Gemini API Key.', 'err');
      }
    } catch (err) {
      setMeetCfgStatus(stEl, `Gagal menghubungi server (${err?.message || 'network error'}).`, 'err');
    }
  }

  function bindMeetingAI() {
    const panel = document.getElementById('meet-ai-panel');
    const openBtn = document.getElementById('meet-ai-btn');
    const titleInput = document.getElementById('meet-title-input');
    if (!panel || !openBtn) return;

    if (titleInput) {
      titleInput.addEventListener('input', () => {
        meetTitleAutoFilled = false;
      });
    }

    openBtn.addEventListener('click', () => {
      const willOpen = panel.classList.contains('hidden');
      panel.classList.toggle('hidden');
      if (willOpen) {
        syncMeetAiUI();
        syncMeetTitleForMode();
        loadMeetingList();
        pollMeetingStatus();
      }
    });

    document.getElementById('close-meet-ai-btn').addEventListener('click', () => {
      panel.classList.add('hidden');
    });

    document.getElementById('meet-open-folder-btn').addEventListener('click', () => {
      fetch('/api/meeting/open-folder', { method: 'POST' }).catch(() => {});
    });

    document.querySelectorAll('.meet-mode-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        meetMode = tab.dataset.mode;
        document.querySelectorAll('.meet-mode-tab').forEach((t) => t.classList.toggle('active', t === tab));
        syncMeetTitleForMode();
      });
    });

    const drawer = document.getElementById('meet-ai-config-drawer');
    const cfgBtn = document.getElementById('meet-ai-config-btn');
    if (cfgBtn && drawer) {
      cfgBtn.addEventListener('click', () => {
        const opening = drawer.classList.contains('hidden');
        drawer.classList.toggle('hidden');
        if (opening && state.meetingAiProvider !== 'gemini') {
          fetchOllamaModels();
        }
      });
    }

    document.querySelectorAll('.meet-provider-tab').forEach((tab) => {
      tab.addEventListener('click', async () => {
        const nextProv = tab.dataset.provider === 'gemini' ? 'gemini' : 'ollama';
        await saveMeetingAiConfig({ meetingAiProvider: nextProv });
        if (nextProv === 'gemini') {
          const hasKey = Boolean((state.meetingGeminiApiKey || '').trim() || meetGeminiEnvConfigured);
          if (!hasKey && drawer) drawer.classList.remove('hidden');
        } else if (drawer && !drawer.classList.contains('hidden')) {
          fetchOllamaModels();
        }
      });
    });

    const ollamaSel = document.getElementById('meet-ollama-model-select');
    if (ollamaSel) {
      ollamaSel.addEventListener('change', () => {
        saveMeetingAiConfig({ meetingOllamaModel: ollamaSel.value || '' });
      });
    }

    const ollamaRefBtn = document.getElementById('meet-ollama-refresh-btn');
    if (ollamaRefBtn) {
      ollamaRefBtn.addEventListener('click', fetchOllamaModels);
    }

    const geminiKeyInp = document.getElementById('meet-gemini-key-input');
    const geminiEyeBtn = document.getElementById('meet-gemini-eye-btn');
    if (geminiEyeBtn && geminiKeyInp) {
      geminiEyeBtn.addEventListener('click', () => {
        const hidden = geminiKeyInp.type === 'password';
        geminiKeyInp.type = hidden ? 'text' : 'password';
      });
    }

    const geminiSel = document.getElementById('meet-gemini-model-select');
    if (geminiSel) {
      geminiSel.addEventListener('change', () => {
        saveMeetingAiConfig({ meetingGeminiModel: geminiSel.value || 'gemini-2.5-flash' });
      });
    }

    const geminiRefBtn = document.getElementById('meet-gemini-refresh-btn');
    if (geminiRefBtn) {
      geminiRefBtn.addEventListener('click', fetchGeminiModels);
    }

    const geminiSaveBtn = document.getElementById('meet-gemini-save-btn');
    if (geminiSaveBtn) {
      geminiSaveBtn.addEventListener('click', async () => {
        const apiKey = geminiKeyInp ? geminiKeyInp.value.trim() : '';
        const model = geminiSel ? geminiSel.value : 'gemini-2.5-flash';
        const stEl = document.getElementById('meet-gemini-status');
        await saveMeetingAiConfig({
          meetingAiProvider: 'gemini',
          meetingGeminiApiKey: apiKey,
          meetingGeminiModel: model,
        });
        if (apiKey || meetGeminiEnvConfigured) {
          await fetchGeminiModels();
        } else {
          setMeetCfgStatus(stEl, 'API Key dikosongkan. Masukkan API Key untuk memakai Gemini.', 'err');
        }
      });
    }

    const aiStudioLink = document.getElementById('meet-aistudio-link');
    if (aiStudioLink) {
      aiStudioLink.addEventListener('click', (e) => {
        e.preventDefault();
        fetch('/api/open-url', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: 'https://aistudio.google.com/apikey' }),
        }).catch(() => {});
      });
    }

    document.getElementById('meet-toggle-rec-btn').addEventListener('click', async () => {
      if (lastSeenMeetState === 'recording') {
        await fetch('/api/meeting/stop', { method: 'POST' }).catch(() => {});
      } else {
        const rawTitle = (titleInput ? titleInput.value : '').trim();
        const title = meetMode === 'offline' && meetTitleAutoFilled ? '' : rawTitle;
        const partInput = document.getElementById('meet-participants-input');
        const participants = meetMode === 'offline' && partInput ? partInput.value.trim() : '';
        const prov = state.meetingAiProvider === 'gemini' ? 'gemini' : 'ollama';
        const aiModel = prov === 'gemini'
          ? (state.meetingGeminiModel || 'gemini-2.5-flash')
          : (state.meetingOllamaModel || '');
        const geminiApiKey = geminiKeyInp ? geminiKeyInp.value.trim() : (state.meetingGeminiApiKey || '');
        try {
          const resp = await fetch('/api/meeting/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              title,
              mode: meetMode,
              participants,
              aiProvider: prov,
              aiModel,
              geminiApiKey,
            }),
          });
          const rdata = await resp.json();
          if (!rdata.ok && rdata.error) {
            const statusTxt = document.getElementById('meet-status-text');
            if (statusTxt) {
              statusTxt.dataset.manualErr = '1';
              statusTxt.textContent = `Gagal: ${rdata.error}`;
            }
          }
        } catch {}
      }
      pollMeetingStatus();
    });

    syncMeetAiUI();
    pollMeetingStatus();
    meetPollTimer = setInterval(pollMeetingStatus, 1000);
  }

  // -------------------- Live CPU & Memory Monitor --------------------
  let lastSysHistory = { cpu: [], mem: [] };

  function renderSysMonChart(cpuSeries, memSeries) {
    const cvs = document.getElementById('sysmon-canvas');
    if (!cvs) return;
    const rect = cvs.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(rect.width);
    const h = Math.round(rect.height);
    if (cvs.width !== Math.round(w * dpr) || cvs.height !== Math.round(h * dpr)) {
      cvs.width = Math.round(w * dpr);
      cvs.height = Math.round(h * dpr);
    }

    const c = cvs.getContext('2d');
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.clearRect(0, 0, w, h);

    const padTop = 7;
    const padBot = 5;
    const padLeft = 26;
    const padRight = 6;
    const plotW = Math.max(10, w - padLeft - padRight);
    const plotH = Math.max(10, h - padTop - padBot);

    // Subtle horizontal gridlines + axis labels
    c.lineWidth = 1;
    c.font = '600 9px "JetBrains Mono", monospace';
    c.fillStyle = 'rgba(255, 255, 255, 0.36)';
    c.textAlign = 'left';
    c.textBaseline = 'middle';

    [100, 50, 0].forEach((val) => {
      const y = padTop + plotH * (1 - val / 100);
      c.strokeStyle = val === 50 ? 'rgba(255, 255, 255, 0.12)' : 'rgba(255, 255, 255, 0.06)';
      c.beginPath();
      c.moveTo(padLeft, y);
      c.lineTo(w - padRight, y);
      c.stroke();
      c.fillText(`${val}`, 4, y);
    });

    const maxSlots = 36;
    const drawSeries = (series, strokeColor, fillTop, fillBot) => {
      if (!Array.isArray(series) || series.length === 0) return;
      const pts = series.slice(-maxSlots);
      const stepX = plotW / (maxSlots - 1);
      const startSlot = maxSlots - pts.length;
      const coords = pts.map((v, i) => {
        const clamped = Math.max(0, Math.min(100, Number(v) || 0));
        return {
          x: padLeft + (startSlot + i) * stepX,
          y: padTop + plotH * (1 - clamped / 100),
        };
      });

      // Area fill
      const grad = c.createLinearGradient(0, padTop, 0, padTop + plotH);
      grad.addColorStop(0, fillTop);
      grad.addColorStop(1, fillBot);

      c.beginPath();
      c.moveTo(coords[0].x, padTop + plotH);
      c.lineTo(coords[0].x, coords[0].y);
      for (let i = 1; i < coords.length; i++) {
        const prev = coords[i - 1];
        const cur = coords[i];
        const midX = (prev.x + cur.x) / 2;
        c.quadraticCurveTo(prev.x, prev.y, midX, (prev.y + cur.y) / 2);
      }
      const last = coords[coords.length - 1];
      c.lineTo(last.x, last.y);
      c.lineTo(last.x, padTop + plotH);
      c.closePath();
      c.fillStyle = grad;
      c.fill();

      // Stroke line
      c.beginPath();
      c.moveTo(coords[0].x, coords[0].y);
      for (let i = 1; i < coords.length; i++) {
        const prev = coords[i - 1];
        const cur = coords[i];
        const midX = (prev.x + cur.x) / 2;
        c.quadraticCurveTo(prev.x, prev.y, midX, (prev.y + cur.y) / 2);
      }
      c.lineTo(last.x, last.y);
      c.strokeStyle = strokeColor;
      c.lineWidth = 1.9;
      c.lineJoin = 'round';
      c.lineCap = 'round';
      c.stroke();

      // Latest sample dot
      c.beginPath();
      c.arc(last.x, last.y, 2.7, 0, Math.PI * 2);
      c.fillStyle = strokeColor;
      c.fill();
    };

    drawSeries(memSeries, '#c084fc', 'rgba(192, 132, 252, 0.24)', 'rgba(192, 132, 252, 0.01)');
    drawSeries(cpuSeries, '#38bdf8', 'rgba(56, 189, 248, 0.28)', 'rgba(56, 189, 248, 0.01)');
  }

  async function loadSystemMetrics() {
    try {
      const res = await fetch('/api/system');
      const d = await res.json();
      if (!d || !d.ok) return;

      const cpuEl = document.getElementById('sys-cpu-val');
      const memEl = document.getElementById('sys-mem-val');
      const memDetEl = document.getElementById('sys-mem-detail');
      const cpuDetEl = document.getElementById('sys-cpu-detail');

      if (cpuEl) cpuEl.textContent = `${Math.round(d.cpu)}%`;
      if (memEl) memEl.textContent = `${Math.round(d.mem)}%`;
      if (memDetEl) memDetEl.textContent = `RAM ${d.memUsedGb} / ${d.memTotalGb} GB`;
      if (cpuDetEl) cpuDetEl.textContent = `${d.cores || 1} Core · Live`;

      lastSysHistory = {
        cpu: (d.history && d.history.cpu) || [d.cpu],
        mem: (d.history && d.history.mem) || [d.mem],
      };
      renderSysMonChart(lastSysHistory.cpu, lastSysHistory.mem);
    } catch {}
  }

  // -------------------- Boot --------------------
  async function boot() {
    try {
      const res = await fetch('/api/state');
      const saved = await res.json();
      state = { ...state, ...saved };
    } catch {}

    // Sync settings inputs
    document.getElementById('setting-name').value = state.userName || 'Bestie';
    document.getElementById('setting-card-opacity').value = state.cardOpacity ?? 34;
    document.getElementById('setting-card-opacity-val').textContent = `${state.cardOpacity ?? 34}%`;
    document.getElementById('setting-card-blur').value = state.cardBlur ?? 18;
    document.getElementById('setting-card-blur-val').textContent = `${state.cardBlur ?? 18}px`;
    document.getElementById('setting-dim').value = state.dimLevel ?? 24;
    document.getElementById('setting-dim-val').textContent = `${state.dimLevel ?? 24}%`;
    document.getElementById('setting-blur').value = state.blurLevel ?? 0;
    document.getElementById('setting-blur-val').textContent = `${state.blurLevel ?? 0}px`;
    document.getElementById('setting-kenburns').checked = state.kenBurns !== false;
    document.getElementById('setting-meeting-notify').checked = state.meetingNotify !== false;
    document.getElementById('setting-gcal-urls').value = (state.gcalUrls || []).join('\n');

    applyTheme(state.theme || 'bento-glass');
    applyGlassVisuals();
    applyWallpaperVisuals();
    updateWallpaperModeBadge();
    renderMood();
    updateEffectButton();
    renderCalendar();
    renderTodos();
    updateClock();
    setInterval(updateClock, 1000);

    bindUI();
    bindRadioUI();
    bindMeetingAI();
    resizeCanvas();
    requestAnimationFrame(renderAmbientLoop);

    loadDailyWallpaper(false);
    loadNews('top', false);
    setInterval(() => loadNews(currentNewsCat, false), 900000);
    loadGoogleCalendar(false);
    setInterval(() => loadGoogleCalendar(false), 600000);
    setInterval(checkMeetingReminders, 3000);
    loadWeather();
    setInterval(loadWeather, 1800000);
    loadSystemMetrics();
    setInterval(loadSystemMetrics, 2000);
    window.addEventListener('resize', () => renderSysMonChart(lastSysHistory.cpu, lastSysHistory.mem));
  }

  boot();
})();
