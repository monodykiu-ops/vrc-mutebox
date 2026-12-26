/**
 * VRC-MuteBox Unified Frontend Controller
 * Automatically connects to local Python OSC Engine (`/api/*`) when running locally,
 * or seamlessly falls back to an interactive client-side VRChat OSC Simulator on GitHub Pages!
 */
(function () {
  'use strict';

  const KAOMOJIS = [
    '(≧▽≦)/',
    '(´・ω・`)',
    '(*´∀`)~♥',
    '(๑•̀ㅂ•́)و✧',
    '(つ´ω`)つ',
    'Σ(っ °Д °;)っ',
    '(˘︶˘).｡.:*♡',
    '❓',
    '✨'
  ];

  const DEFAULT_PHRASES = [
    { id: 'p1', category: '打招呼', label: '👋 晚上好', text: '晚上好呀！(≧▽≦)/' },
    { id: 'p2', category: '打招呼', label: '📝 无麦打字中', text: '我是无麦党，正在打字回复请稍等~ 📝' },
    { id: 'p3', category: '互动', label: '✨ 夸夸模型', text: '你的模型改得超好看！！✨' },
    { id: 'p4', category: '互动', label: '📸 求拍合照', text: '可以一起拍张合照吗？📸(*´∀`)~♥' },
    { id: 'p5', category: '互动', label: '⭕ 点头同意', text: '（疯狂点头！）嗯嗯没问题！(๑•̀ㅂ•́)و✧' },
    { id: 'p6', category: '状态', label: '🍵 暂离倒水', text: '去倒杯水马上回来~ 🍵' },
    { id: 'p7', category: '状态', label: '🔋 设备没电', text: '头显/追踪器快没电啦，我去插个线 🔋' },
    { id: 'p8', category: '状态', label: '🌙 准备晚安', text: '今天玩得很开心，准备下线睡觉啦，晚安~ 🌙' }
  ];

  const I18N = {
    zh: {
      langBtn: '🌐 EN',
      subtitle: 'VRChat 无麦党 (Mute) & 听歌挂机党轻量 OSC 气泡控制台',
      connChecking: '正在检测本地 OSC 服务…',
      connLive: '已连接本地 OSC 引擎',
      connSim: '在线交互模拟器（未连接本地后台）',
      simBanner: '⚠️ 当前尚未连接本地 OSC 后台服务（纯网页无法直接向 VRChat 发送 UDP 数据包）。请运行本地 VRC-MuteBox（--web 模式）或 start_windows.bat，本页面将自动连接游戏！',
      stageTag: '🥽 VRChat 头顶气泡实时预览',
      btnTest: '🧪 发送测试气泡',
      btnClear: '清空头顶气泡',
      bubbleEmpty: '（头顶气泡当前为空，输入文字或点击下方快捷短语即可上屏~）',
      holdPrefix: '聊天优先驻留 ',
      mirrorTip: '💡 为什么看不到自己的气泡？VRChat 第一人称视角不会在屏幕正中间渲染你自己的头顶气泡——请站在世界镜子前，或按 R 打开圆盘菜单 → Options → Personal Mirror（随身镜）即可看到！',
      composerTag: '⌨️ 实时打字上屏（打字时游戏内自动显示“...”输入气泡）',
      notifySfx: '🔔 发送带提示音',
      chatPlaceholder: '在此输入想说的话（按 Enter 立即发送到头顶气泡，Shift+Enter 换行）…',
      btnSend: '发送上屏 ↵',
      kaoHint: '颜文字：',
      afkOn: '💤 AFK 暂离挂机中（点击解除）',
      afkOff: '💤 开启 AFK 暂离挂机',
      tickerOn: '🎵 状态/音乐轮播运行中',
      tickerOff: '🎵 开启状态/音乐自动轮播',
      btnKbSend: '⌨️ 填入游戏内键盘',
      phraseTag: '⚡ 无麦党快捷短语宏面板（点击即刻上屏）',
      catAll: '全部',
      catGreet: '打招呼',
      catInteract: '互动',
      catStatus: '状态',
      editTitle: '编辑快捷短语',
      editLabel: '按钮名称',
      editText: '发送内容',
      btnCancel: '取消',
      btnSave: '保存',
      btnEdit: '编辑',
      npLabelPh: '按钮名（如：🙏 谢谢）',
      npTextPh: '发送气泡内容（如：非常感谢！！(≧▽≦)/）',
      btnAddPhrase: '+ 添加短语',
      settingsTag: '🎵 听歌识别 & 状态轮播配置',
      noPlayer: '未检测到播放器',
      lblCustom: '个人签名 / 常驻状态 {custom}',
      lblMusic: '手动覆盖歌名（留空则自动识别网易云/QQ音乐/Spotify）',
      musicPh: '留空自动抓取桌面播放器歌名…',
      lblTemplates: '轮播模板（每行一条，可用变量：{music} {time} {focus} {custom}）',
      lblInterval: '轮播间隔（秒，≥4s 防刷屏）',
      lblHold: '聊天优先驻留时长（秒）',
      lblHybrid: '双行融合模式（发聊天消息时，第 2 行同时保留当前音乐/状态）',
      lblAfkMsg: 'AFK 暂离文案（支持 {afk_duration} 自动计时）',
      lblSyncAfk: 'AFK 时同步触发模型 Bool 参数：',
      btnSaveConfig: '💾 保存轮播与状态设置',
      historyTag: '🕒 已发历史（点击重发）',
      historyEmpty: '暂无发送记录',
      oscTag: '📡 OSC UDP 数据包实时监控',
      oscEmpty: '等待发送 OSC 数据包…',
      gaugeChars: '字',
      gaugeLines: '行',
      errEmpty: '名称和内容不能为空',
      errSave: '保存失败，请检查连接后重试'
    },
    en: {
      langBtn: '🌐 日本語',
      subtitle: 'Lightweight VRChat OSC Chatbox & Music Status Console for Mute Players',
      connChecking: 'Detecting local OSC service…',
      connLive: 'Connected to local OSC engine',
      connSim: 'Interactive Web Simulator (local backend offline)',
      simBanner: '⚠️ Not connected to local OSC backend (browsers cannot send UDP packets directly to VRChat). Start VRC-MuteBox (--web) locally to auto-connect!',
      stageTag: '🥽 VRChat Overhead Chatbox Preview',
      btnTest: '🧪 Test Bubble',
      btnClear: 'Clear Bubble',
      bubbleEmpty: '(Your overhead chatbox is empty — type below or click a quick phrase!)',
      holdPrefix: 'Chat Hold ',
      mirrorTip: '💡 Can’t see your own bubble? VRChat hides your own chatbox in first-person view — stand in front of a World Mirror or open Action Menu (R) → Options → Personal Mirror!',
      composerTag: '⌨️ Live Chat Composer (syncs "..." typing indicator in VRChat)',
      notifySfx: '🔔 Notification Sound',
      chatPlaceholder: 'Type a message (Enter to send immediately, Shift+Enter for newline)…',
      btnSend: 'Send ↵',
      kaoHint: 'Kaomoji:',
      afkOn: '💤 AFK Active (Click to disable)',
      afkOff: '💤 Enable AFK Mode',
      tickerOn: '🎵 Status / Music Ticker Running',
      tickerOff: '🎵 Enable Status / Music Ticker',
      btnKbSend: '⌨️ Fill In-Game Keyboard',
      phraseTag: '⚡ Quick Phrases Deck (Click to send)',
      catAll: 'All',
      catGreet: 'Greet',
      catInteract: 'Interact',
      catStatus: 'Status',
      editTitle: 'Edit Quick Phrase',
      editLabel: 'Button Label',
      editText: 'Message Text',
      btnCancel: 'Cancel',
      btnSave: 'Save',
      btnEdit: 'Edit',
      npLabelPh: 'Label (e.g. 🙏 Thanks)',
      npTextPh: 'Bubble text (e.g. Thank you! (≧▽≦)/)',
      btnAddPhrase: '+ Add Phrase',
      settingsTag: '🎵 Music Detection & Status Ticker',
      noPlayer: 'No music player detected',
      lblCustom: 'Custom Status {custom}',
      lblMusic: 'Manual Track Override (blank = auto-detect)',
      musicPh: 'Leave blank to auto-detect desktop player…',
      lblTemplates: 'Ticker Templates (1/line: {music} {time} {focus} {custom})',
      lblInterval: 'Ticker Interval (sec, ≥4s)',
      lblHold: 'Chat Priority Hold (sec)',
      lblHybrid: 'Hybrid 2-Line Mode (keep music/status on line 2 while chatting)',
      lblAfkMsg: 'AFK Message (supports {afk_duration})',
      lblSyncAfk: 'Sync Avatar Bool Parameter on AFK:',
      btnSaveConfig: '💾 Save Ticker & Status Settings',
      historyTag: '🕒 Recent History (Click to resend)',
      historyEmpty: 'No messages sent yet',
      oscTag: '📡 Live OSC UDP Monitor',
      oscEmpty: 'Waiting for OSC packets…',
      gaugeChars: 'chars',
      gaugeLines: 'lines',
      errEmpty: 'Label and message cannot be empty.',
      errSave: 'Save failed. Please check local backend connection.'
    },
    ja: {
      langBtn: '🌐 中文',
      subtitle: 'VRChat 無言勢・デスクトップ勢向け軽量 OSC チャットボックス＆曲名表示ツール',
      connChecking: 'ローカル OSC サービスを確認中…',
      connLive: 'ローカル OSC エンジン接続済み',
      connSim: 'オンラインシミュレーター（ローカル未接続）',
      simBanner: '⚠️ ローカルの OSC バックエンドに接続されていません。ローカルで VRC-MuteBox (--web) を起動すると自動接続します。',
      stageTag: '🥽 VRChat 頭上チャットボックス プレビュー',
      btnTest: '🧪 テスト送信',
      btnClear: 'チャット消去',
      bubbleEmpty: '（頭上チャットは空です。文字を入力するか下の定型文をクリックしてください）',
      holdPrefix: 'チャット優先表示 ',
      mirrorTip: '💡 自分のチャットが見えない場合：VRChat では一人称視点で自分の吹き出しは表示されません。ワールドの鏡または Action Menu（R）→ Options → Personal Mirror で確認できます！',
      composerTag: '⌨️ リアルタイム入力（入力中は頭上に「・・・」を表示）',
      notifySfx: '🔔 通知音を鳴らす',
      chatPlaceholder: 'メッセージを入力（Enter で即送信、Shift+Enter で改行）…',
      btnSend: '送信 ↵',
      kaoHint: '顔文字：',
      afkOn: '💤 離席モード中（クリックで解除）',
      afkOff: '💤 離席モード ON',
      tickerOn: '🎵 ステータス・曲名ローテーション実行中',
      tickerOff: '🎵 ステータス・曲名自動表示を ON',
      btnKbSend: '⌨️ ゲーム内キーボードへ入力',
      phraseTag: '⚡ 定型文ショートカット（クリックで即送信）',
      catAll: 'すべて',
      catGreet: 'あいさつ',
      catInteract: '交流',
      catStatus: '状態',
      editTitle: '定型文を編集',
      editLabel: 'ボタン名',
      editText: '送信テキスト',
      btnCancel: 'キャンセル',
      btnSave: '保存',
      btnEdit: '編集',
      npLabelPh: 'ボタン名（例：🙏 ありがとう）',
      npTextPh: '送信内容（例：ありがとうございます！(≧▽≦)/）',
      btnAddPhrase: '+ 定型文を追加',
      settingsTag: '🎵 曲名自動取得 & ローテーション設定',
      noPlayer: '再生中のメディアなし',
      lblCustom: 'カスタムステータス {custom}',
      lblMusic: '曲名の手動上書き（空欄で自動取得）',
      musicPh: '空欄にすると再生中の曲を自動取得します…',
      lblTemplates: 'ローテーションテンプレート（1行1件：{music} {time} {focus} {custom}）',
      lblInterval: '更新間隔（秒・4秒以上）',
      lblHold: 'チャット優先表示時間（秒）',
      lblHybrid: '2行ハイブリッド表示（チャット送信時も2行目に曲・状態を残す）',
      lblAfkMsg: '離席メッセージ（{afk_duration} で経過時間を自動表示）',
      lblSyncAfk: '離席時にアバター Bool パラメーターを同期：',
      btnSaveConfig: '💾 設定を保存して適用',
      historyTag: '🕒 送信履歴（クリックで再送）',
      historyEmpty: '送信履歴はまだありません',
      oscTag: '📡 OSC UDP パケットモニター',
      oscEmpty: 'OSC パケット待機中…',
      gaugeChars: '文字',
      gaugeLines: '行',
      errEmpty: 'ボタン名と送信内容を入力してください。',
      errSave: '保存に失敗しました。ローカル接続を確認してください。'
    }
  };

  const LANG_ORDER = ['zh', 'en', 'ja'];

  function getLang() {
    const cur = state.config && state.config.language;
    return LANG_ORDER.indexOf(cur) !== -1 ? cur : 'zh';
  }

  function tr(key) {
    const lang = getLang();
    return (I18N[lang] && I18N[lang][key]) || I18N.zh[key] || key;
  }

  function applyStaticI18n() {
    const lang = getLang();
    document.documentElement.lang = lang === 'en' ? 'en' : lang === 'ja' ? 'ja' : 'zh-CN';
    const langBtn = document.getElementById('btn-lang-toggle');
    if (langBtn) langBtn.textContent = tr('langBtn');
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      el.textContent = tr(el.getAttribute('data-i18n'));
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(function (el) {
      el.placeholder = tr(el.getAttribute('data-i18n-placeholder'));
    });
    updateInputGauge();
  }

  let isLiveBackend = false;
  let apiBase = '';
  let pollFailCount = 0;
  let activeCategory = 'all';
  let typingDebounce = null;
  let simAfkStart = null;
  let simTemplateIdx = 0;

  let state = {
    config: {
      oscHost: '127.0.0.1',
      oscPort: 9000,
      notifySoundOnChat: true,
      chatHoldSeconds: 12,
      hybridOverlay: true,
      tickerEnabled: true,
      tickerIntervalSeconds: 6,
      templates: ['💬 {custom} | 🕒 {time}', '🎵 {music}', '{focus} | 🕒 {time}'],
      customStatus: '无麦安静听大家聊天中 (´・ω・`)',
      manualMusic: '',
      afkEnabled: false,
      afkMessage: '💤 AFK 暂离挂机中（已离开 {afk_duration}）',
      afkAvatarParam: 'AFK',
      syncAfkAvatarParam: false,
      language: 'zh',
      quickPhrases: DEFAULT_PHRASES.slice()
    },
    runtime: {
      currentBubble: '',
      isTyping: false,
      detectedMusic: 'YOASOBI - 群青 (模拟播放器)',
      detectedFocus: '🥽 VRChat 游玩中',
      chatHoldRemaining: 0
    },
    history: [],
    oscLogs: []
  };

  // DOM References
  const appVersionEl = document.getElementById('app-version');
  const connDotEl = document.getElementById('conn-dot');
  const connTextEl = document.getElementById('conn-text');
  const vrcBubbleEl = document.getElementById('vrc-bubble');
  const vrcBubbleTextEl = document.getElementById('vrc-bubble-text');
  const vrcTypingPillEl = document.getElementById('vrc-typing-pill');
  const holdBadgeEl = document.getElementById('hold-badge');
  const charGaugeEl = document.getElementById('char-gauge');

  const chatInputEl = document.getElementById('chat-input');
  const chkNotifySfxEl = document.getElementById('chk-notify-sfx');
  const btnToggleAfkEl = document.getElementById('btn-toggle-afk');
  const btnToggleTickerEl = document.getElementById('btn-toggle-ticker');
  const phraseGridEl = document.getElementById('phrase-grid');

  const musicSensorPillEl = document.getElementById('music-sensor-pill');
  const focusSensorLabelEl = document.getElementById('focus-sensor-label');
  const oscTargetLabelEl = document.getElementById('osc-target-label');
  const historyListEl = document.getElementById('history-list');
  const oscLogBoxEl = document.getElementById('osc-log-box');

  const cfgCustomStatusEl = document.getElementById('cfg-custom-status');
  const cfgManualMusicEl = document.getElementById('cfg-manual-music');
  const cfgTemplatesEl = document.getElementById('cfg-templates');
  const cfgIntervalEl = document.getElementById('cfg-interval');
  const cfgHoldSecEl = document.getElementById('cfg-hold-sec');
  const cfgHybridEl = document.getElementById('cfg-hybrid');
  const cfgAfkMsgEl = document.getElementById('cfg-afk-msg');
  const cfgSyncAfkParamEl = document.getElementById('cfg-sync-afk-param');
  const cfgAfkParamEl = document.getElementById('cfg-afk-param');

  function nowTimeStr() {
    const d = new Date();
    return d.toTimeString().slice(0, 8);
  }

  function nowShortClock() {
    const d = new Date();
    return d.toTimeString().slice(0, 5);
  }

  function sanitizeVrcText(text) {
    if (!text) return '';
    const lines = String(text).replace(/\r\n/g, '\n').split('\n').slice(0, 9);
    const joined = lines.join('\n');
    return joined.length > 144 ? joined.slice(0, 143) + '…' : joined;
  }

  function updateInputGauge() {
    const val = chatInputEl.value || '';
    const lines = val ? val.split('\n').length : 1;
    charGaugeEl.textContent =
      val.length + ' / 144 ' + tr('gaugeChars') + ' · ' + lines + ' / 9 ' + tr('gaugeLines');
  }

  function pulseBubble() {
    vrcBubbleEl.classList.remove('pulse');
    void vrcBubbleEl.offsetWidth;
    vrcBubbleEl.classList.add('pulse');
  }

  function populateFormFromConfig(cfg) {
    chkNotifySfxEl.checked = cfg.notifySoundOnChat !== false;
    cfgCustomStatusEl.value = cfg.customStatus || '';
    cfgManualMusicEl.value = cfg.manualMusic || '';
    cfgTemplatesEl.value = (cfg.templates || []).join('\n');
    cfgIntervalEl.value = cfg.tickerIntervalSeconds || 6;
    cfgHoldSecEl.value = cfg.chatHoldSeconds || 12;
    cfgHybridEl.checked = cfg.hybridOverlay !== false;
    cfgAfkMsgEl.value = cfg.afkMessage || '';
    cfgSyncAfkParamEl.checked = !!cfg.syncAfkAvatarParam;
    cfgAfkParamEl.value = cfg.afkAvatarParam || 'AFK';
  }

  const rendered = new Map();
  function changed(key, value) {
    const signature = JSON.stringify(value);
    if (rendered.get(key) === signature) return false;
    rendered.set(key, signature);
    return true;
  }

  function renderUI(skipFormInputs) {
    const cfg = state.config;
    const rt = state.runtime;
    const simBannerEl = document.getElementById('sim-banner');

    const lang = getLang();
    if (changed('lang', lang)) {
      applyStaticI18n();
    }

    if (changed('status', [lang, state.version, isLiveBackend, cfg.oscHost, cfg.oscPort, cfg.manualMusic,
      cfg.afkEnabled, cfg.tickerEnabled, rt.detectedFocus, rt.detectedMusic,
      rt.currentBubble, rt.isTyping, Math.ceil(rt.chatHoldRemaining || 0)])) {
      if (appVersionEl && state.version) {
        appVersionEl.textContent = 'v' + state.version;
      }
      if (isLiveBackend) {
        connDotEl.className = 'dot live';
        connTextEl.textContent =
          tr('connLive') + ' (udp://' + cfg.oscHost + ':' + cfg.oscPort + ')';
        if (simBannerEl) simBannerEl.hidden = true;
      } else {
        connDotEl.className = 'dot sim';
        connTextEl.textContent = tr('connSim');
        if (simBannerEl) simBannerEl.hidden = false;
      }

      oscTargetLabelEl.textContent = cfg.oscHost + ':' + cfg.oscPort;
      focusSensorLabelEl.textContent = rt.detectedFocus || '🥽 VRChat';
      musicSensorPillEl.textContent = rt.detectedMusic
        ? '🎵 ' + rt.detectedMusic
        : cfg.manualMusic
        ? '🎵 ' + cfg.manualMusic
        : tr('noPlayer');

      // Overhead Bubble
      if (rt.currentBubble) {
        vrcBubbleTextEl.textContent = rt.currentBubble;
        vrcBubbleTextEl.classList.remove('placeholder');
      } else {
        vrcBubbleTextEl.textContent = tr('bubbleEmpty');
        vrcBubbleTextEl.classList.add('placeholder');
      }

      vrcTypingPillEl.hidden = !rt.isTyping;

      if (rt.chatHoldRemaining && rt.chatHoldRemaining > 0) {
        holdBadgeEl.hidden = false;
        holdBadgeEl.textContent = tr('holdPrefix') + Math.ceil(rt.chatHoldRemaining) + 's';
      } else {
        holdBadgeEl.hidden = true;
      }

      // Mode Buttons
      btnToggleAfkEl.classList.toggle('active-afk', !!cfg.afkEnabled);
      btnToggleAfkEl.textContent = cfg.afkEnabled ? tr('afkOn') : tr('afkOff');

      btnToggleTickerEl.classList.toggle('active-ticker', !!cfg.tickerEnabled);
      btnToggleTickerEl.textContent = cfg.tickerEnabled ? tr('tickerOn') : tr('tickerOff');

    }

    if (!skipFormInputs) {
      populateFormFromConfig(cfg);
    }

    renderPhrases();
    if (changed('history', [lang, state.history])) renderHistory();
    if (changed('logs', [lang, state.oscLogs])) renderLogs();
  }

  const editor = document.getElementById('phrase-editor');
  const editForm = editor.querySelector('form');
  editForm.querySelector('button[type=button]').onclick = () => editor.close();
  editForm.onsubmit = async (event) => {
    event.preventDefault();
    const label = editForm.elements.label.value.trim();
    const text = editForm.elements.text.value.trim();
    if (!label || !text) return alert(tr('errEmpty'));
    const next = state.config.quickPhrases.map(item =>
      item.id === editor.dataset.id ? { ...item, label, text } : item);
    try {
      await saveConfigPatch({ quickPhrases: next });
      editor.close();
    } catch (err) {
      alert(tr('errSave'));
    }
  };

  function renderPhrases() {
    const list = state.config.quickPhrases || [];
    if (!changed('phrases', [getLang(), activeCategory, list])) return;
    const filtered = list.filter(function (p) {
      return activeCategory === 'all' || p.category === activeCategory;
    });

    phraseGridEl.innerHTML = '';
    filtered.forEach(function (item) {
      const card = document.createElement('div');
      card.className = 'phrase-card';
      card.innerHTML =
        '<div class="phrase-title"></div><div class="phrase-body"></div><button type="button" class="phrase-edit"></button><button class="phrase-del" title="Delete">✕</button>';
      card.querySelector('.phrase-title').textContent = item.label;
      card.querySelector('.phrase-body').textContent = item.text;
      card.querySelector('.phrase-edit').textContent = tr('btnEdit');

      card.addEventListener('click', function (ev) {
        if (ev.target.classList.contains('phrase-edit')) {
          editor.dataset.id = item.id;
          editForm.elements.label.value = item.label;
          editForm.elements.text.value = item.text;
          editor.showModal();
          return;
        }
        if (ev.target.classList.contains('phrase-del')) {
          ev.stopPropagation();
          deletePhrase(item.id);
          return;
        }
        sendChat(item.text, true);
      });
      phraseGridEl.appendChild(card);
    });
  }

  function renderHistory() {
    historyListEl.innerHTML = '';
    if (!state.history || state.history.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-box';
      empty.textContent = tr('historyEmpty');
      historyListEl.appendChild(empty);
    } else {
      state.history.forEach(function (h) {
        const row = document.createElement('div');
        row.className = 'hist-item';
        row.title = '点击重新发送上屏';
        const txtSpan = document.createElement('span');
        txtSpan.textContent = h.text;
        const timeSpan = document.createElement('span');
        timeSpan.className = 'hist-time';
        timeSpan.textContent = h.time;
        row.appendChild(txtSpan);
        row.appendChild(timeSpan);
        row.addEventListener('click', function () {
          sendChat(h.text, true);
        });
        historyListEl.appendChild(row);
      });
    }

  }

  function renderLogs() {
    oscLogBoxEl.innerHTML = '';
    if (!state.oscLogs || state.oscLogs.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-box';
      empty.textContent = tr('oscEmpty');
      oscLogBoxEl.appendChild(empty);
    } else {
      state.oscLogs.forEach(function (log) {
        const div = document.createElement('div');
        div.className = 'osc-row';
        const addrEl = document.createElement('strong');
        addrEl.textContent = String(log.address || '');
        div.appendChild(document.createTextNode('[' + String(log.time || '') + '] '));
        div.appendChild(addrEl);
        div.appendChild(
          document.createTextNode(' ' + String(log.summary || '') + ' (' + String(log.bytes || 0) + 'B)')
        );
        oscLogBoxEl.appendChild(div);
      });
    }
  }

  // --- Simulator Helpers (for GitHub Pages Static Demo) ---
  function simLogOsc(address, summary, approxBytes) {
    state.oscLogs.unshift({
      time: nowTimeStr(),
      address: address,
      summary: summary,
      bytes: approxBytes
    });
    if (state.oscLogs.length > 25) state.oscLogs.pop();
  }

  function simRenderStatusLine() {
    const cfg = state.config;
    if (cfg.afkEnabled) {
      const secs = simAfkStart ? Math.max(0, Math.floor((Date.now() - simAfkStart) / 1000)) : 0;
      const dur = secs >= 60 ? Math.floor(secs / 60) + 'm' : secs + 's';
      return (cfg.afkMessage || '💤 AFK ({afk_duration})').replace('{afk_duration}', dur);
    }
    const tpls = (cfg.templates || []).filter(Boolean);
    if (tpls.length === 0) return '';
    const tpl = tpls[simTemplateIdx % tpls.length];
    simTemplateIdx = (simTemplateIdx + 1) % tpls.length;
    const music = cfg.manualMusic || state.runtime.detectedMusic || '暂无播放音乐';
    return tpl
      .replace(/\{time\}/g, nowShortClock())
      .replace(/\{music\}/g, music)
      .replace(/\{focus\}/g, state.runtime.detectedFocus)
      .replace(/\{custom\}/g, cfg.customStatus || '在线');
  }

  // --- API / Action Dispatchers ---
  async function apiPost(path, payload) {
    const resp = await fetch(apiBase + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {})
    });
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    return resp.json();
  }

  let lastTypingAt = -Infinity;
  let pendingTyping = null;

  function cancelTypingTimers() {
    clearTimeout(typingDebounce);
    clearTimeout(pendingTyping);
    lastTypingAt = -Infinity;
  }

  function markBackendDisconnected() {
    if (isLiveBackend) {
      isLiveBackend = false;
      pollFailCount = 0;
      renderUI(true);
    }
  }

  async function sendChat(rawText, immediate) {
    const clean = (rawText || '').trim();
    if (!clean) return;
    cancelTypingTimers();

    if (isLiveBackend) {
      try {
        const data = await apiPost('/api/chat', {
          text: clean,
          notify: chkNotifySfxEl.checked,
          immediate: immediate !== false
        });
        state = Object.assign(state, data);
        pulseBubble();
        renderUI(true);
        return;
      } catch (_err) {
        markBackendDisconnected();
        return;
      }
    }

    // Simulator Mode
    state.runtime.isTyping = false;
    let out = clean;
    if (state.config.tickerEnabled && state.config.hybridOverlay) {
      const sLine = simRenderStatusLine();
      if (sLine) out = clean + '\n' + sLine;
    }
    out = sanitizeVrcText(out);
    state.runtime.currentBubble = out;
    state.runtime.chatHoldRemaining = Number(state.config.chatHoldSeconds || 12);
    state.history.unshift({ time: nowTimeStr(), text: clean });
    simLogOsc(
      '/chatbox/input',
      JSON.stringify(out) + ' (immediate=' + (immediate !== false) + ', notify=' + chkNotifySfxEl.checked + ')',
      24 + new TextEncoder().encode(out).length
    );
    pulseBubble();
    renderUI(true);
  }

  function setTypingState(active) {
    clearTimeout(typingDebounce);
    clearTimeout(pendingTyping);
    if (active) {
      typingDebounce = setTimeout(() => setTypingState(false), 4200);
      const remaining = 2000 - (performance.now() - lastTypingAt);
      if (isLiveBackend && remaining > 0) {
        // A trailing update keeps the engine's 4.5s timeout aligned with the last edit.
        pendingTyping = setTimeout(() => publishTyping(true), remaining);
        return;
      }
    }
    publishTyping(active);
  }

  function publishTyping(active) {
    lastTypingAt = active ? performance.now() : -Infinity;
    if (isLiveBackend) {
      if (state.runtime.isTyping !== active) {
        state.runtime.isTyping = active;
        renderUI(true);
      }
      apiPost('/api/typing', { active }).catch(() => { lastTypingAt = -Infinity; });
    } else if (state.runtime.isTyping !== active) {
      state.runtime.isTyping = active;
      simLogOsc('/chatbox/typing', 'typing=' + active, 20);
      renderUI(true);
    }
  }

  async function clearBubble() {
    if (isLiveBackend) {
      try {
        const data = await apiPost('/api/clear', {});
        state = Object.assign(state, data);
        renderUI(true);
      } catch (_err) {
        markBackendDisconnected();
      }
      return;
    }
    state.runtime.currentBubble = '';
    state.runtime.chatHoldRemaining = 0;
    simLogOsc('/chatbox/input', '"" (clear)', 28);
    renderUI(true);
  }

  async function saveConfigPatch(patch) {
    if (isLiveBackend) {
      try {
        const data = await apiPost('/api/config', patch);
        state = Object.assign(state, data);
        renderUI(false);
        return;
      } catch (err) {
        markBackendDisconnected();
        throw err;
      }
    }
    const prevAfk = state.config.afkEnabled;
    Object.assign(state.config, patch);
    if (state.config.afkEnabled && !prevAfk) {
      simAfkStart = Date.now();
      if (state.config.syncAfkAvatarParam) {
        simLogOsc('/avatar/parameters/' + state.config.afkAvatarParam, 'True', 28);
      }
      state.runtime.currentBubble = sanitizeVrcText(simRenderStatusLine());
      simLogOsc('/chatbox/input', '[AFK] ' + JSON.stringify(state.runtime.currentBubble), 56);
    } else if (!state.config.afkEnabled && prevAfk) {
      simAfkStart = null;
      if (state.config.syncAfkAvatarParam) {
        simLogOsc('/avatar/parameters/' + state.config.afkAvatarParam, 'False', 28);
      }
    }
    try {
      localStorage.setItem('vrc_mutebox_sim_cfg', JSON.stringify(state.config));
    } catch (_err) {
      // Ignore storage restriction
    }
    renderUI(false);
  }

  async function deletePhrase(id) {
    const next = (state.config.quickPhrases || []).filter(function (p) {
      return p.id !== id;
    });
    try {
      await saveConfigPatch({ quickPhrases: next });
    } catch (_err) {
      // Disconnected banner already shown
    }
  }

  // Build Kaomoji Strip
  const kaomojiBarEl = document.getElementById('kaomoji-bar');
  KAOMOJIS.forEach(function (kao) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'kao-btn';
    btn.textContent = kao;
    btn.addEventListener('click', function () {
      chatInputEl.value = (chatInputEl.value || '') + kao;
      chatInputEl.focus();
      updateInputGauge();
      setTypingState(true);
    });
    kaomojiBarEl.appendChild(btn);
  });

  // Event Listeners
  chatInputEl.addEventListener('input', function () {
    updateInputGauge();
    const hasText = chatInputEl.value.trim().length > 0;
    setTypingState(hasText);
  });

  chatInputEl.addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter' && !ev.shiftKey) {
      ev.preventDefault();
      const msg = chatInputEl.value;
      if (!msg.trim()) return;
      chatInputEl.value = '';
      updateInputGauge();
      sendChat(msg, true);
    }
  });

  document.getElementById('btn-send').addEventListener('click', function () {
    const msg = chatInputEl.value;
    if (!msg.trim()) return;
    chatInputEl.value = '';
    updateInputGauge();
    sendChat(msg, true);
  });

  document.getElementById('btn-kb-send').addEventListener('click', function () {
    const msg = chatInputEl.value || '你好呀~';
    chatInputEl.value = '';
    updateInputGauge();
    sendChat(msg, false);
  });

  document.getElementById('btn-clear-bubble').addEventListener('click', clearBubble);

  const btnTestBubbleEl = document.getElementById('btn-test-bubble');
  if (btnTestBubbleEl) {
    btnTestBubbleEl.addEventListener('click', function () {
      sendChat('🎉 VRC-MuteBox OSC 连接成功！(≧▽≦)/', true);
    });
  }

  const btnLangToggleEl = document.getElementById('btn-lang-toggle');
  if (btnLangToggleEl) {
    btnLangToggleEl.addEventListener('click', function () {
      const idx = LANG_ORDER.indexOf(getLang());
      const nextLang = LANG_ORDER[(idx + 1) % LANG_ORDER.length];
      saveConfigPatch({ language: nextLang }).catch(function () {});
    });
  }

  btnToggleAfkEl.addEventListener('click', function () {
    saveConfigPatch({ afkEnabled: !state.config.afkEnabled });
  });

  btnToggleTickerEl.addEventListener('click', function () {
    saveConfigPatch({ tickerEnabled: !state.config.tickerEnabled });
  });

  chkNotifySfxEl.addEventListener('change', function () {
    saveConfigPatch({ notifySoundOnChat: chkNotifySfxEl.checked });
  });

  document.querySelectorAll('#phrase-cat-tabs .cat-tab').forEach(function (tab) {
    tab.addEventListener('click', function () {
      document.querySelectorAll('#phrase-cat-tabs .cat-tab').forEach(function (t) {
        t.classList.remove('active');
      });
      tab.classList.add('active');
      activeCategory = tab.getAttribute('data-cat') || 'all';
      renderPhrases();
    });
  });

  document.getElementById('add-phrase-form').addEventListener('submit', async function (ev) {
    ev.preventDefault();
    const cat = document.getElementById('np-cat').value;
    const labelInput = document.getElementById('np-label');
    const textInput = document.getElementById('np-text');
    const label = labelInput.value.trim();
    const text = textInput.value.trim();
    if (!label || !text) return;

    const next = (state.config.quickPhrases || []).concat([
      { id: 'p_' + Date.now(), category: cat, label: label, text: text }
    ]);
    labelInput.value = '';
    textInput.value = '';
    await saveConfigPatch({ quickPhrases: next });
  });

  document.getElementById('btn-save-config').addEventListener('click', async function () {
    const templates = cfgTemplatesEl.value
      .split('\n')
      .map(function (s) {
        return s.trim();
      })
      .filter(Boolean);

    try {
      await saveConfigPatch({
        customStatus: cfgCustomStatusEl.value.trim(),
        manualMusic: cfgManualMusicEl.value.trim(),
        templates: templates,
        tickerIntervalSeconds: Math.max(4, Number(cfgIntervalEl.value || 6)),
        chatHoldSeconds: Math.max(4, Number(cfgHoldSecEl.value || 12)),
        hybridOverlay: cfgHybridEl.checked,
        afkMessage: cfgAfkMsgEl.value.trim(),
        syncAfkAvatarParam: cfgSyncAfkParamEl.checked,
        afkAvatarParam: cfgAfkParamEl.value.trim() || 'AFK'
      });
    } catch (_err) {
      alert('保存失败，请检查本地后台是否正在运行');
    }
  });

  // Probe either relative /api/state (when opened on localhost:7860) OR http://127.0.0.1:7860 (when opened from GitHub Pages / file://)
  async function probeLiveBackend() {
    const candidates = ['', 'http://127.0.0.1:7860'];
    for (let i = 0; i < candidates.length; i++) {
      const base = candidates[i];
      if (base === '' && location.protocol === 'file:') continue;
      try {
        const resp = await fetch(base + '/api/state', { cache: 'no-store' });
        if (resp.ok) {
          const data = await resp.json();
          if (data && data.ok) {
            apiBase = base;
            isLiveBackend = true;
            state = Object.assign(state, data);
            return true;
          }
        }
      } catch (_err) {
        // Try next candidate
      }
    }
    return false;
  }

  // Boot & Live Sync Loop
  async function boot() {
    await probeLiveBackend();

    if (!isLiveBackend) {
      try {
        const saved = localStorage.getItem('vrc_mutebox_sim_cfg');
        if (saved) {
          Object.assign(state.config, JSON.parse(saved));
        }
      } catch (_err) {
        // Ignore
      }
      // Show a friendly initial preview bubble in Simulator Mode
      state.runtime.currentBubble = '晚上好呀！(≧▽≦)/\n🎵 YOASOBI - 群青 (模拟播放器)';
      simLogOsc('/chatbox/input', '"晚上好呀！(≧▽≦)/\\n🎵 YOASOBI - 群青"', 68);
    }

    renderUI(false);

    // Poll backend in Live Mode, or run simulated ticker in Demo Mode
    setInterval(async function () {
      if (isLiveBackend) {
        try {
          const resp = await fetch(apiBase + '/api/state', { cache: 'no-store' });
          if (resp.ok) {
            const data = await resp.json();
            if (data && data.ok) {
              pollFailCount = 0;
              if (data.version) state.version = data.version;
              if (data.config) state.config = data.config;
              state.runtime = data.runtime;
              state.history = data.history;
              state.oscLogs = data.oscLogs;
              renderUI(true);
              return;
            }
          }
          pollFailCount += 1;
          if (pollFailCount >= 2) markBackendDisconnected();
        } catch (_err) {
          pollFailCount += 1;
          if (pollFailCount >= 2) markBackendDisconnected();
        }
      } else {
        // Auto-upgrade to Live Mode as soon as user starts start_windows.bat!
        const connected = await probeLiveBackend();
        if (connected) {
          renderUI(false);
          return;
        }
        if (state.runtime.chatHoldRemaining > 0) {
          state.runtime.chatHoldRemaining = Math.max(0, state.runtime.chatHoldRemaining - 1);
        }
        if (
          (state.config.tickerEnabled || state.config.afkEnabled) &&
          state.runtime.chatHoldRemaining === 0
        ) {
          const line = sanitizeVrcText(simRenderStatusLine());
          if (line && line !== state.runtime.currentBubble) {
            state.runtime.currentBubble = line;
            simLogOsc('/chatbox/input', '[Ticker] ' + JSON.stringify(line), 48);
          }
        }
        renderUI(true);
      }
    }, 1500);
  }

  boot();
})();
