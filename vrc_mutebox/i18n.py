"""
VRC-MuteBox Internationalization (i18n) — Chinese (zh), English (en) & Japanese (ja)
Zero-dependency translation table shared by the desktop overlay and runtime dialogs.
"""
from __future__ import annotations

from typing import Dict

SUPPORTED_LANGUAGES = ("zh", "en", "ja")

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "zh": {
        "lang_toggle": "🌐 EN",
        "pill_ready": "VRC-MuteBox 就绪",
        "pill_idle_hint": "按 {hotkey} 极速打字上屏",
        "pill_panel": "⚙ 面板",
        "chat_send": "发送 ↵",
        "chat_clear": "清空气泡",
        "chat_hint": "Enter 发送回游戏 · Esc 取消",
        "drawer_ticker_on": "🎵 轮播: 开",
        "drawer_ticker_off": "🎵 轮播: 关",
        "drawer_afk_on": "💤 AFK: 开",
        "drawer_afk_off": "💤 AFK: 关",
        "drawer_sfx_on": "🔔 提示音: 开",
        "drawer_sfx_off": "🔕 提示音: 关",
        "drawer_clear": "🧹 清空",
        "tab_phrases": "⚡ 快捷短语 (Alt+1~8)",
        "tab_settings": "⚙ 轮播与热键设置",
        "music_none": "未检测到桌面音乐播放器",
        "hotkey_conflict_banner": "⚠ 热键被其他软件占用: {keys}（可在设置更换）",
        "phrase_default_label": "短语",
        "phrase_edit": "编辑",
        "phrase_add": "+ 添加",
        "phrase_placeholder_label": "🙏 谢谢",
        "phrase_placeholder_text": "非常感谢！！(≧▽≦)/",
        "edit_dialog_title": "编辑快捷短语",
        "edit_field_label": "按钮名称",
        "edit_field_text": "发送内容（Shift+Enter 换行）",
        "edit_empty_error": "名称和内容不能为空",
        "btn_save": "保存",
        "btn_cancel": "取消",
        "settings_hotkey": "呼出打字快捷键 (如 Alt+Q / F8)",
        "settings_opacity": "悬浮窗透明度 (0.60 ~ 1.0)",
        "settings_custom": "常驻签名 {custom}",
        "settings_music": "手动覆盖歌名 (留空自动抓网易云/QQ/Spotify)",
        "settings_templates": "轮播模板 (每行一条，支持 {custom} {music} {time} {focus})",
        "settings_interval": "轮播间隔 (秒 ≥4)",
        "settings_hold": "聊天驻留时长 (秒)",
        "settings_afk_msg": "AFK 挂机文案 (支持 {afk_duration})",
        "settings_hybrid": "双行融合模式（发聊天时第 2 行保留音乐/状态）",
        "settings_save": "💾 保存设置并立即生效",
        "settings_saved": "✅ 已保存生效！",
        "warn_hotkey_format_title": "快捷键格式错误",
        "warn_hotkey_format_body": "{err}\n示例格式: Alt+Q, F8, Ctrl+Space",
        "warn_hotkey_conflict_title": "快捷键冲突",
        "warn_hotkey_conflict_body": (
            "以下全局快捷键已被其他程序占用，注册失败：\n{keys}\n\n"
            "建议更换其他快捷键（如 F8 / Ctrl+Alt+Q）。"
        ),
        "already_running_title": "VRC-MuteBox 已在运行",
        "already_running_body": (
            "VRC-MuteBox 悬浮窗已经在屏幕右上角运行啦！\n"
            "直接按 {hotkey} 即可呼出打字条。"
        ),
    },
    "en": {
        "lang_toggle": "🌐 日本語",
        "pill_ready": "VRC-MuteBox Ready",
        "pill_idle_hint": "Press {hotkey} to chat",
        "pill_panel": "⚙ Panel",
        "chat_send": "Send ↵",
        "chat_clear": "Clear",
        "chat_hint": "Enter Send & Return · Esc Cancel",
        "drawer_ticker_on": "🎵 Ticker: ON",
        "drawer_ticker_off": "🎵 Ticker: OFF",
        "drawer_afk_on": "💤 AFK: ON",
        "drawer_afk_off": "💤 AFK: OFF",
        "drawer_sfx_on": "🔔 SFX: ON",
        "drawer_sfx_off": "🔕 SFX: OFF",
        "drawer_clear": "🧹 Clear",
        "tab_phrases": "⚡ Phrases (Alt+1~8)",
        "tab_settings": "⚙ Ticker & Hotkeys",
        "music_none": "No music player detected",
        "hotkey_conflict_banner": "⚠ Hotkey conflict: {keys} (change in Settings)",
        "phrase_default_label": "Phrase",
        "phrase_edit": "Edit",
        "phrase_add": "+ Add",
        "phrase_placeholder_label": "🙏 Thanks",
        "phrase_placeholder_text": "Thank you so much! (≧▽≦)/",
        "edit_dialog_title": "Edit Quick Phrase",
        "edit_field_label": "Button Label",
        "edit_field_text": "Message Text (Shift+Enter for newline)",
        "edit_empty_error": "Label and message cannot be empty.",
        "btn_save": "Save",
        "btn_cancel": "Cancel",
        "settings_hotkey": "Quick Chat Hotkey (e.g. Alt+Q / F8)",
        "settings_opacity": "Overlay Opacity (0.60 ~ 1.0)",
        "settings_custom": "Custom Status {custom}",
        "settings_music": "Manual Track Override (blank = auto-detect)",
        "settings_templates": "Ticker Templates (1/line: {custom} {music} {time} {focus})",
        "settings_interval": "Ticker Interval (sec ≥4)",
        "settings_hold": "Chat Hold Duration (sec)",
        "settings_afk_msg": "AFK Message (supports {afk_duration})",
        "settings_hybrid": "Hybrid 2-Line Mode (keep status on line 2 while chatting)",
        "settings_save": "💾 Save & Apply",
        "settings_saved": "✅ Saved!",
        "warn_hotkey_format_title": "Invalid Hotkey",
        "warn_hotkey_format_body": "{err}\nExamples: Alt+Q, F8, Ctrl+Space",
        "warn_hotkey_conflict_title": "Hotkey Conflict",
        "warn_hotkey_conflict_body": (
            "The following global hotkeys are already in use by another app:\n{keys}\n\n"
            "Try another hotkey (e.g. F8 or Ctrl+Alt+Q)."
        ),
        "already_running_title": "VRC-MuteBox Is Already Running",
        "already_running_body": (
            "VRC-MuteBox overlay is already running in the corner of your screen!\n"
            "Press {hotkey} to open the quick chat bar."
        ),
    },
    "ja": {
        "lang_toggle": "🌐 中文",
        "pill_ready": "VRC-MuteBox 待機中",
        "pill_idle_hint": "{hotkey} でクイック入力",
        "pill_panel": "⚙ パネル",
        "chat_send": "送信 ↵",
        "chat_clear": "消去",
        "chat_hint": "Enter 送信して復帰 · Esc キャンセル",
        "drawer_ticker_on": "🎵 自動表示: ON",
        "drawer_ticker_off": "🎵 自動表示: OFF",
        "drawer_afk_on": "💤 離席: ON",
        "drawer_afk_off": "💤 離席: OFF",
        "drawer_sfx_on": "🔔 通知音: ON",
        "drawer_sfx_off": "🔕 通知音: OFF",
        "drawer_clear": "🧹 消去",
        "tab_phrases": "⚡ 定型文 (Alt+1~8)",
        "tab_settings": "⚙ 自動表示・キー設定",
        "music_none": "再生中のメディアなし",
        "hotkey_conflict_banner": "⚠ キー競合: {keys}（設定で変更可能）",
        "phrase_default_label": "定型文",
        "phrase_edit": "編集",
        "phrase_add": "+ 追加",
        "phrase_placeholder_label": "🙏 ありがとう",
        "phrase_placeholder_text": "ありがとうございます！(≧▽≦)/",
        "edit_dialog_title": "定型文を編集",
        "edit_field_label": "ボタン名",
        "edit_field_text": "送信テキスト（Shift+Enter で改行）",
        "edit_empty_error": "ボタン名と送信テキストを入力してください。",
        "btn_save": "保存",
        "btn_cancel": "キャンセル",
        "settings_hotkey": "チャット起動キー (例: Alt+Q / F8)",
        "settings_opacity": "ウィンドウ不透明度 (0.60 ~ 1.0)",
        "settings_custom": "カスタムステータス {custom}",
        "settings_music": "曲名の手動上書き (空欄で自動取得)",
        "settings_templates": "ローテーション (1行1件: {custom} {music} {time} {focus})",
        "settings_interval": "更新間隔 (秒 ≥4)",
        "settings_hold": "チャット優先表示 (秒)",
        "settings_afk_msg": "離席メッセージ ({afk_duration} 対応)",
        "settings_hybrid": "2行ハイブリッド表示（チャット中も2行目に曲・状態を表示）",
        "settings_save": "💾 保存して適用",
        "settings_saved": "✅ 保存しました！",
        "warn_hotkey_format_title": "ショートカット形式エラー",
        "warn_hotkey_format_body": "{err}\n例: Alt+Q, F8, Ctrl+Space",
        "warn_hotkey_conflict_title": "ショートカットキー競合",
        "warn_hotkey_conflict_body": (
            "以下のグローバルキーは他のアプリで使用中のため登録できませんでした：\n{keys}\n\n"
            "別のキー（例: F8 や Ctrl+Alt+Q）に変更してください。"
        ),
        "already_running_title": "VRC-MuteBox は起動中です",
        "already_running_body": (
            "VRC-MuteBox はすでに画面の隅で起動しています！\n"
            "{hotkey} を押すと入力バーが開きます。"
        ),
    },
}


def normalize_lang(lang: object) -> str:
    if isinstance(lang, str) and lang.lower() in SUPPORTED_LANGUAGES:
        return lang.lower()
    return "zh"


def next_lang(lang: object) -> str:
    cur = normalize_lang(lang)
    idx = SUPPORTED_LANGUAGES.index(cur)
    return SUPPORTED_LANGUAGES[(idx + 1) % len(SUPPORTED_LANGUAGES)]


def t(lang: object, key: str, **kwargs: object) -> str:
    code = normalize_lang(lang)
    template = TRANSLATIONS[code].get(key) or TRANSLATIONS["zh"].get(key, key)
    return template.format(**kwargs) if kwargs else template
