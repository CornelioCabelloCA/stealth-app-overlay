import sys
import os
import io
import re
import json
import time
import ctypes
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QSlider, QComboBox, QLineEdit, QGraphicsDropShadowEffect,
    QSizeGrip, QTextEdit, QStackedWidget, QScrollArea, QSystemTrayIcon,
    QMenu, QFileDialog
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QBuffer, QIODevice,
    QPropertyAnimation, QEasingCurve, QPoint, QSize, QTimer, pyqtProperty,
    QRect, QParallelAnimationGroup, QSequentialAnimationGroup, QEvent
)
from PyQt6.QtGui import QPixmap, QColor, QFont, QIcon, QCursor, QAction, QImageWriter
from PyQt6.QtWebEngineWidgets import QWebEngineView
import keyboard
import google.generativeai as genai
from PIL import Image
import markdown

# ==========================================
# PATHS
# ==========================================
APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")

# ==========================================
# DEFAULT SETTINGS
# ==========================================
DEFAULT_SETTINGS = {
    "api_key": "",
    "model": "gemini-2.5-flash",
    "mode": "Screenshot",
    "opacity": 90,
    "size_preset": "Medium",
    "pinned": True,
    "window_x": 100,
    "window_y": 100,
    "context_text": "",
    "context_file_path": ""
}

SIZE_PRESETS = {
    "Medium": (520, 700),
    "Large": (700, 900),
}

AVAILABLE_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-pro",
]

# ==========================================
# SETTINGS MANAGER
# ==========================================
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                saved = json.load(f)
            merged = {**DEFAULT_SETTINGS, **saved}
            # Migrate old "Small" preset
            if merged.get("size_preset") == "Small":
                merged["size_preset"] = "Medium"
            return merged
        except Exception:
            pass
    return dict(DEFAULT_SETTINGS)

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass


# ==========================================
# COLORS
# ==========================================
COL_BG         = "#0D0F14"
COL_SURFACE    = "#161820"
COL_BORDER     = "#2A2D3A"
COL_ACCENT     = "#6C63FF"
COL_ACCENT2    = "#A78BFA"
COL_TEXT       = "#E8EAED"
COL_TEXT2      = "#7B8099"
COL_RED        = "#FF6B6B"


# ==========================================
# HTML TEMPLATE
# ==========================================
def build_html_template(font_size=14):
    return f"""<!DOCTYPE html>
<html>
<head>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/styles/atom-one-dark.min.css">
<script src="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/highlight.min.js"></script>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        background-color: {COL_BG};
        color: {COL_TEXT};
        font-family: 'Segoe UI', 'Inter', sans-serif;
        font-size: {font_size}px;
        line-height: 1.75;
        padding: 14px 16px 14px 18px;
    }}
    h1 {{ font-size: 1.4em; color: #ffffff; font-weight: 700; margin: 14px 0 8px; }}
    h2 {{ font-size: 1.2em; color: #f0f0f0; font-weight: 700; margin: 12px 0 6px; }}
    h3, h4 {{ font-size: 1.05em; color: #e0e0e0; font-weight: 700; margin: 10px 0 5px; }}
    strong, b {{ color: #ffffff; font-weight: 700; }}
    em, i {{ color: #c8c8c8; }}
    p {{ margin-bottom: 8px; }}
    code {{
        background-color: rgba(255,255,255,0.08);
        color: #e8a060;
        padding: 2px 6px;
        border-radius: 4px;
        font-family: 'Cascadia Code', 'Consolas', monospace;
        font-size: 0.9em;
    }}
    pre {{
        background-color: #111118;
        padding: 12px 14px;
        border-radius: 8px;
        overflow-x: auto;
        margin: 8px 0;
        border: 1px solid rgba(255,255,255,0.06);
    }}
    pre code {{
        background-color: transparent;
        padding: 0;
        color: #d4d4d4;
        font-size: 0.88em;
    }}
    ul, ol {{ padding-left: 22px; margin-bottom: 8px; }}
    li {{ margin-bottom: 3px; }}
    table {{
        border-collapse: collapse;
        width: 100%;
        margin: 10px 0;
        font-size: 0.92em;
    }}
    th, td {{
        border: 1px solid rgba(255,255,255,0.12);
        padding: 6px 10px;
        text-align: left;
    }}
    th {{
        background-color: rgba(255,255,255,0.06);
        color: #ffffff;
        font-weight: 700;
    }}
    hr {{ border: none; border-top: 1px solid rgba(255,255,255,0.1); margin: 14px 0; }}
    .katex {{ font-size: 1.3em; color: #f0f0f0; }}
    .katex-display {{ margin: 12px 0; overflow-x: auto; font-size: 1.15em; }}
    blockquote {{
        border-left: 3px solid rgba(255,255,255,0.3);
        margin: 8px 0;
        padding: 6px 14px;
        background-color: rgba(255,255,255,0.03);
        border-radius: 0 6px 6px 0;
    }}
    a {{ color: #a0b8e0; text-decoration: none; }}
    .placeholder {{ color: {COL_TEXT2}; font-style: italic; text-align: center; padding: 40px 0; }}
    .spinner-container {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 50px 0;
    }}
    .spinner {{
        width: 36px; height: 36px;
        border: 3px solid rgba(108,99,255,0.15);
        border-top: 3px solid {COL_ACCENT};
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
    }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .spinner-text {{ color: {COL_TEXT2}; margin-top: 14px; font-size: 13px; }}
    .meta-info {{ color: {COL_TEXT2}; font-size: 11px; margin-top: 12px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.06); }}

    /* Scrollbar */
    ::-webkit-scrollbar {{ width: 4px; }}
    ::-webkit-scrollbar-track {{ background: transparent; }}
    ::-webkit-scrollbar-thumb {{ background: transparent; border-radius: 2px; }}
    body:hover ::-webkit-scrollbar-thumb {{ background: {COL_ACCENT}; }}
</style>
</head>
<body>
__CONTENT__
<script>
    renderMathInElement(document.body, {{
        delimiters: [
            {{left: '$$', right: '$$', display: true}},
            {{left: '$', right: '$', display: false}},
            {{left: '\\\\(', right: '\\\\)', display: false}},
            {{left: '\\\\[', right: '\\\\]', display: true}}
        ],
        throwOnError: false
    }});
    hljs.highlightAll();
</script>
</body>
</html>"""


def get_placeholder_html(font_size=14):
    t = build_html_template(font_size)
    return t.replace("__CONTENT__", '<p class="placeholder">Press Capture or Ctrl+Shift+Z to get started</p>')

def get_loading_html(font_size=14, msg="Analyzing screenshot..."):
    t = build_html_template(font_size)
    return t.replace("__CONTENT__", f'<div class="spinner-container"><div class="spinner"></div><p class="spinner-text">{msg}</p></div>')


def markdown_to_html(text, font_size=14, meta=""):
    math_blocks = []
    def save_math(match):
        idx = len(math_blocks)
        math_blocks.append(match.group(0))
        return f"MATHPLACEHOLDER{idx}END"

    protected = re.sub(r'\$\$(.+?)\$\$', save_math, text, flags=re.DOTALL)
    protected = re.sub(r'(?<!\\)\$(.+?)(?<!\\)\$', save_math, protected)  # avoid matching \$
    protected = re.sub(r'\\\[(.*?)\\\]', save_math, protected, flags=re.DOTALL)
    protected = re.sub(r'\\\((.*?)\\\)', save_math, protected)

    html_body = markdown.markdown(protected, extensions=['tables', 'fenced_code', 'nl2br'])

    for idx, block in enumerate(math_blocks):
        html_body = html_body.replace(f"MATHPLACEHOLDER{idx}END", block)

    if meta:
        html_body += f'\n<p class="meta-info">{meta}</p>'

    template = build_html_template(font_size)
    return template.replace("__CONTENT__", html_body)


# ==========================================
# GEMINI STREAMING WORKER THREAD
# ==========================================
class GeminiWorker(QThread):
    chunk_received = pyqtSignal(str)   # partial text chunk
    success_signal = pyqtSignal(str)   # full text (name changed from 'finished' to avoid shadowing QThread's built-in parameterless signal)
    error = pyqtSignal(str)

    def __init__(self, api_key, model_name, image_bytes=None, prompt="", context_text="", context_file_path=""):
        super().__init__()
        self.api_key = api_key
        self.model_name = model_name
        self.image_bytes = image_bytes
        self.prompt = prompt
        self.context_text = context_text
        self.context_file_path = context_file_path

    def run(self):
        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)
            
            # Formulate final prompt
            final_prompt = self.prompt
            if self.context_text.strip():
                final_prompt = f"Additional Context/Rules:\n{self.context_text.strip()}\n\n---\n\n{self.prompt}"

            content = [final_prompt]
            if self.image_bytes:
                content.append({"mime_type": "image/jpeg", "data": self.image_bytes})

            # Handle attached context files
            if self.context_file_path and os.path.exists(self.context_file_path):
                ext = self.context_file_path.lower().split('.')[-1]
                if ext == "pdf":
                    with open(self.context_file_path, "rb") as f:
                        pdf_bytes = f.read()
                    content.append({"mime_type": "application/pdf", "data": pdf_bytes})
                elif ext in ["png", "jpg", "jpeg", "webp"]:
                    try:
                        ctx_img = Image.open(self.context_file_path).convert("RGB")
                        img_byte_arr = io.BytesIO()
                        ctx_img.save(img_byte_arr, format='JPEG', quality=80)
                        content.append({"mime_type": "image/jpeg", "data": img_byte_arr.getvalue()})
                    except Exception as e:
                        pass
                elif ext in ["txt", "md", "csv"]:
                    try:
                        with open(self.context_file_path, "r", encoding="utf-8") as f:
                            text_data = f.read()
                        content.insert(0, f"Attached Document Content:\n{text_data}\n\n")
                    except Exception:
                        pass

            # Stream the response
            full_text = ""
            response = model.generate_content(content, stream=True)
            for chunk in response:
                # Some streaming chunks may not contain any text parts (e.g. finish_reason != normal),
                # and the SDK "quick accessor" may raise when no text Part exists.
                try:
                    chunk_text = chunk.text
                except Exception:
                    chunk_text = None
                if chunk_text:
                    full_text += chunk_text
                    self.chunk_received.emit(full_text)

            self.success_signal.emit(full_text)
        except Exception as e:
            self.error.emit(str(e))


# ==========================================
# CUSTOM TITLE BAR
# ==========================================
class TitleBar(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self._drag_pos = None
        self.setFixedHeight(40)
        self.setObjectName("TitleBar")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(4)

        # Drag handle (invisible spacer area for dragging)
        drag_handle = QLabel("⠿")
        drag_handle.setObjectName("DragHandle")
        drag_handle.setFixedWidth(20)
        layout.addWidget(drag_handle)

        # Tab buttons
        self.tab_assistant = QPushButton("Assistant")
        self.tab_assistant.setObjectName("TabBtn")
        self.tab_assistant.setCheckable(True)
        self.tab_assistant.setChecked(True)
        self.tab_assistant.clicked.connect(lambda: parent.switch_tab(0))
        layout.addWidget(self.tab_assistant)

        self.tab_thinking = QPushButton("🧠 Thinking")
        self.tab_thinking.setObjectName("TabBtn")
        self.tab_thinking.setCheckable(True)
        self.tab_thinking.clicked.connect(lambda: parent.switch_tab(1))
        layout.addWidget(self.tab_thinking)

        self.tab_settings = QPushButton("Settings")
        self.tab_settings.setObjectName("TabBtn")
        self.tab_settings.setCheckable(True)
        self.tab_settings.clicked.connect(lambda: parent.switch_tab(2))
        layout.addWidget(self.tab_settings)

        layout.addStretch()

        # Ghost mode button
        self.ghost_btn = QPushButton("👻")
        self.ghost_btn.setObjectName("TitleBtn")
        self.ghost_btn.setToolTip("Ghost Mode — Ctrl+Shift+G")
        self.ghost_btn.setFixedSize(30, 30)
        self.ghost_btn.clicked.connect(parent.toggle_ghost)
        layout.addWidget(self.ghost_btn)

        # Minimize
        min_btn = QPushButton("—")
        min_btn.setObjectName("TitleBtn")
        min_btn.setFixedSize(30, 30)
        min_btn.clicked.connect(parent.showMinimized)
        layout.addWidget(min_btn)

        # Close
        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseBtn")
        close_btn.setFixedSize(30, 30)
        close_btn.clicked.connect(parent.close)
        layout.addWidget(close_btn)

    def set_active_tab(self, idx):
        self.tab_assistant.setChecked(idx == 0)
        self.tab_thinking.setChecked(idx == 1)
        self.tab_settings.setChecked(idx == 2)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.parent_window.pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.parent_window.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


# ==========================================
# SETTINGS TAB (Full Page)
# ==========================================
class SettingsTab(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.setObjectName("SettingsTab")

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setObjectName("SettingsScroll")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        inner = QWidget()
        inner.setObjectName("SettingsInner")
        self.inner_layout = QVBoxLayout(inner)
        self.inner_layout.setContentsMargins(20, 16, 20, 16)
        self.inner_layout.setSpacing(0)

        # --- Appearance Section ---
        self._add_section("APPEARANCE")

        # Opacity
        opacity_row = self._make_row("Window Opacity")
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setObjectName("SettingsSlider")
        self.opacity_slider.setRange(20, 100)
        self.opacity_slider.setValue(parent.settings.get("opacity", 90))
        self.opacity_label = QLabel(f"{parent.settings.get('opacity', 90)}%")
        self.opacity_label.setObjectName("SettingsValueLabel")
        self.opacity_label.setFixedWidth(40)
        self.opacity_slider.valueChanged.connect(self._on_opacity)
        row_r = QHBoxLayout()
        row_r.addWidget(self.opacity_slider)
        row_r.addWidget(self.opacity_label)
        row_r_w = QWidget()
        row_r_w.setLayout(row_r)
        opacity_row.addWidget(row_r_w)
        self._end_row(opacity_row)

        # Size Preset
        size_row = self._make_row("Window Size")
        size_btns = QHBoxLayout()
        size_btns.setSpacing(8)
        self.size_buttons = {}
        for name in ("Medium", "Large"):
            btn = QPushButton(name)
            btn.setObjectName("PresetBtn")
            btn.setCheckable(True)
            btn.setChecked(name == parent.settings.get("size_preset", "Medium"))
            btn.clicked.connect(lambda checked, n=name: self._on_size(n))
            size_btns.addWidget(btn)
            self.size_buttons[name] = btn
        size_w = QWidget()
        size_w.setLayout(size_btns)
        size_row.addWidget(size_w)
        self._end_row(size_row)

        # --- API Section ---
        self._add_section("API CONFIGURATION")

        # API Key
        api_row = self._make_row("API Key")
        self.api_input = QLineEdit()
        self.api_input.setObjectName("SettingsInput")
        self.api_input.setPlaceholderText("Paste your Gemini API key")
        self.api_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_input.setText(parent.settings.get("api_key", ""))
        api_row.addWidget(self.api_input)
        self._end_row(api_row)

        # Model
        model_row = self._make_row("Model")
        self.model_combo = QComboBox()
        self.model_combo.setObjectName("SettingsCombo")
        self.model_combo.addItems(AVAILABLE_MODELS)
        current_model = parent.settings.get("model", "gemini-2.5-flash")
        if current_model in AVAILABLE_MODELS:
            self.model_combo.setCurrentText(current_model)
        model_row.addWidget(self.model_combo)
        self._end_row(model_row)

        # --- Mode Section ---
        self._add_section("MODE")

        mode_row = self._make_row("Input Mode")
        self.mode_combo = QComboBox()
        self.mode_combo.setObjectName("SettingsCombo")
        self.mode_combo.addItems(["Screenshot", "Type a question"])
        self.mode_combo.setCurrentText(parent.settings.get("mode", "Screenshot"))
        self.mode_combo.currentTextChanged.connect(self._on_mode)
        mode_row.addWidget(self.mode_combo)
        self._end_row(mode_row)

        # --- Context Section ---
        self._add_section("CONTEXT (FORMULA BOOKLET)")
        
        ctx_text_row = self._make_row("Custom Text")
        self.ctx_text = QTextEdit()
        self.ctx_text.setObjectName("QuestionInput")
        self.ctx_text.setPlaceholderText("Paste custom formula, rules, or extra context here...")
        self.ctx_text.setFixedHeight(60)
        self.ctx_text.setText(parent.settings.get("context_text", ""))
        ctx_text_row.addWidget(self.ctx_text)
        
        ctx_file_row = self._make_row("Attached File")
        self.ctx_file_lbl = QLabel(parent.settings.get("context_file_path", "No file selected"))
        self.ctx_file_lbl.setObjectName("SettingsValueLabel")
        self.ctx_file_lbl.setWordWrap(True)
        
        ctx_btns = QHBoxLayout()
        ctx_btns.setContentsMargins(0, 0, 0, 0)
        self.ctx_load_btn = QPushButton("Load File...")
        self.ctx_load_btn.setObjectName("SecondaryBtn")
        self.ctx_load_btn.clicked.connect(self._on_load_context)
        
        self.ctx_clear_btn = QPushButton("Clear Default")
        self.ctx_clear_btn.setObjectName("SecondaryBtn")
        self.ctx_clear_btn.clicked.connect(self._on_clear_context)
        
        ctx_btns.addWidget(self.ctx_load_btn)
        ctx_btns.addWidget(self.ctx_clear_btn)
        
        file_col = QVBoxLayout()
        file_col.setContentsMargins(0, 0, 0, 0)
        file_col.addWidget(self.ctx_file_lbl)
        
        btn_container = QWidget()
        btn_container.setLayout(ctx_btns)
        file_col.addWidget(btn_container)
        
        ctx_file_row.addLayout(file_col)

        self._end_row(ctx_text_row)
        
        container = QWidget()
        container.setObjectName("SettingsRow")
        container.setLayout(ctx_file_row)
        container.setFixedHeight(80) # Larger height for the file label and buttons
        self.inner_layout.addWidget(container)
        self.inner_layout.addSpacing(4)

        # --- Shortcuts reference ---
        self._add_section("KEYBOARD SHORTCUTS")
        shortcuts = QLabel(
            "Ctrl+Shift+Z — Capture (Brain→Body)\n"
            "Ctrl+Shift+G — Toggle Ghost Mode\n"
            "Alt+↑ / Alt+↓ — Scroll Active Tab\n"
        )
        shortcuts.setObjectName("ShortcutsList")
        shortcuts.setWordWrap(True)
        self.inner_layout.addWidget(shortcuts)

        # Spacer
        self.inner_layout.addStretch()

        # Save button
        self.save_btn = QPushButton("💾  Save Settings")
        self.save_btn.setObjectName("SaveBtn")
        self.save_btn.clicked.connect(self._save)
        self.inner_layout.addWidget(self.save_btn)

        scroll.setWidget(inner)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _add_section(self, title):
        lbl = QLabel(title)
        lbl.setObjectName("SectionHeader")
        self.inner_layout.addSpacing(12)
        self.inner_layout.addWidget(lbl)
        self.inner_layout.addSpacing(6)

    def _make_row(self, label_text):
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        lbl = QLabel(label_text)
        lbl.setObjectName("SettingsLabel")
        lbl.setFixedWidth(110)
        row.addWidget(lbl)
        return row

    def _end_row(self, row_layout):
        container = QWidget()
        container.setObjectName("SettingsRow")
        container.setLayout(row_layout)
        container.setFixedHeight(48)
        self.inner_layout.addWidget(container)
        self.inner_layout.addSpacing(4)

    def _on_opacity(self, value):
        self.opacity_label.setText(f"{value}%")
        self.parent_window.settings["opacity"] = value
        self.parent_window.setWindowOpacity(value / 100.0)

    def _on_size(self, name):
        w, h = SIZE_PRESETS[name]
        self.parent_window.resize(w, h)
        self.parent_window.settings["size_preset"] = name
        for n, btn in self.size_buttons.items():
            btn.setChecked(n == name)

    def _on_mode(self, text):
        self.parent_window.settings["mode"] = text
        self.parent_window.update_mode_ui()

    def _on_load_context(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Context File", "", 
            "Supported Files (*.pdf *.txt *.md *.png *.jpg *.jpeg);;All Files (*)"
        )
        if file_path:
            self.ctx_file_lbl.setText(file_path)

    def _on_clear_context(self):
        self.ctx_file_lbl.setText("No file selected")
        self.ctx_text.clear()

    def _save(self):
        # Gather all values
        self.parent_window.settings["api_key"] = self.api_input.text()
        self.parent_window.settings["model"] = self.model_combo.currentText()
        self.parent_window.settings["mode"] = self.mode_combo.currentText()
        self.parent_window.settings["context_text"] = self.ctx_text.toPlainText()
        
        file_path = self.ctx_file_lbl.text()
        if file_path == "No file selected":
            file_path = ""
        self.parent_window.settings["context_file_path"] = file_path
        
        save_settings(self.parent_window.settings)
        self.parent_window.info_label.setText("  ✓ Settings saved!")
        QTimer.singleShot(2000, lambda: self.parent_window.info_label.setText("  Ready"))


# ==========================================
# MAIN APPLICATION WINDOW
# ==========================================
class OverlayApp(QWidget):
    capture_signal = pyqtSignal()
    ghost_signal = pyqtSignal()
    scroll_up_signal = pyqtSignal()
    scroll_down_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self._drag_pos = None
        self._last_response_text = ""
        self._ghost_mode = False
        self._current_font_size = 14
        self._capture_start_time = 0.0
        self._stream_text = ""
        self._brain_text = ""
        self._captured_image_bytes = b""
        self.initUI()
        self.setup_hotkeys()
        self.setup_stealth()
        self.setup_tray()
        self.fade_in()

        # Render debounce for streaming text
        self._render_timer = QTimer(self)
        # Rendering markdown into a QWebEngineView can get expensive during streaming.
        # Limit updates to reduce UI CPU load.
        self._render_timer.setInterval(400)  # max ~2.5 fps
        self._render_timer.timeout.connect(self._process_render_queue)
        self._render_timer.start()

        self._pending_brain_render = False
        self._pending_body_render = False
        self._last_brain_render_len = 0
        self._last_body_render_len = 0
        # Minimum new text before re-rendering streamed markdown.
        self._render_min_delta_chars = 250

    def initUI(self):
        # Window flags: Frameless + AlwaysOnTop + Tool (hidden from taskbar)
        flags = (Qt.WindowType.FramelessWindowHint
                 | Qt.WindowType.WindowStaysOnTopHint
                 | Qt.WindowType.Tool)
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("AI Overlay")
        self.setMinimumSize(400, 500)

        # Initial size
        preset = self.settings.get("size_preset", "Medium")
        w, h = SIZE_PRESETS.get(preset, (520, 700))
        self.resize(w, h)
        self.move(self.settings.get("window_x", 100), self.settings.get("window_y", 100))

        # ====== MAIN CONTAINER ======
        self.container = QWidget(self)
        self.container.setObjectName("GlassContainer")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 140))
        self.container.setGraphicsEffect(shadow)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.addWidget(self.container)

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # Title bar
        self.title_bar = TitleBar(self)
        container_layout.addWidget(self.title_bar)

        # Status label
        self.info_label = QLabel("  Ready — Press Capture or Ctrl+Shift+Z")
        self.info_label.setObjectName("StatusLabel")
        self.info_label.setFixedHeight(24)
        container_layout.addWidget(self.info_label)

        # ====== STACKED WIDGET (tabs) ======
        self.stack = QStackedWidget()
        self.stack.setObjectName("StackedArea")

        # --- Page 0: Assistant ---
        assistant_page = QWidget()
        assistant_page.setObjectName("AssistantPage")
        a_layout = QVBoxLayout(assistant_page)
        a_layout.setContentsMargins(0, 0, 0, 0)
        a_layout.setSpacing(0)

        # Response web view with left accent border
        self.response_wrapper = QWidget()
        self.response_wrapper.setObjectName("ResponseWrapper")
        rw_layout = QHBoxLayout(self.response_wrapper)
        rw_layout.setContentsMargins(0, 0, 0, 0)
        rw_layout.setSpacing(0)

        self.web_view = QWebEngineView()
        self.web_view.setObjectName("ResponseView")
        self._current_font_size = self._calc_font_size()
        self.web_view.setHtml(get_placeholder_html(self._current_font_size))
        self.web_view.page().setBackgroundColor(QColor(13, 15, 20))
        rw_layout.addWidget(self.web_view)

        a_layout.addWidget(self.response_wrapper)

        # Question input (hidden by default)
        self.question_input = QTextEdit()
        self.question_input.setObjectName("QuestionInput")
        self.question_input.setPlaceholderText("Type your question here...")
        self.question_input.setFixedHeight(60)
        self.question_input.setVisible(self.settings.get("mode") == "Type a question")
        # Send question on Enter (Shift+Enter = newline)
        self.question_input.installEventFilter(self)
        a_layout.addWidget(self.question_input)

        self.stack.addWidget(assistant_page)

        # --- Page 1: Thinking (Brain) ---
        thinking_page = QWidget()
        thinking_page.setObjectName("ThinkingPage")
        t_layout = QVBoxLayout(thinking_page)
        t_layout.setContentsMargins(0, 0, 0, 0)
        t_layout.setSpacing(0)

        self.thinking_wrapper = QWidget()
        self.thinking_wrapper.setObjectName("ThinkingWrapper")
        tw_layout = QHBoxLayout(self.thinking_wrapper)
        tw_layout.setContentsMargins(0, 0, 0, 0)
        tw_layout.setSpacing(0)

        self.thinking_view = QWebEngineView()
        self.thinking_view.setObjectName("ResponseView")
        self.thinking_view.setHtml(self._get_thinking_placeholder())
        self.thinking_view.page().setBackgroundColor(QColor(13, 15, 20))
        tw_layout.addWidget(self.thinking_view)

        t_layout.addWidget(self.thinking_wrapper)
        self.stack.addWidget(thinking_page)

        # --- Page 2: Settings ---
        self.settings_tab = SettingsTab(self)
        self.stack.addWidget(self.settings_tab)

        container_layout.addWidget(self.stack)

        # ====== SHORTCUTS BAR ======
        shortcuts_bar = QLabel(
            "  Ctrl+Shift+Z  Capture  │  Alt+↑/↓  Scroll  │  ⚙ Settings  │  👻 Ghost"
        )
        shortcuts_bar.setObjectName("ShortcutsBar")
        shortcuts_bar.setFixedHeight(22)
        container_layout.addWidget(shortcuts_bar)

        # ====== BOTTOM BUTTON ROW ======
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(12, 6, 12, 10)
        btn_row.setSpacing(8)

        self.capture_btn = QPushButton("📷  Capture Screen")
        self.capture_btn.setObjectName("PrimaryBtn")
        self.capture_btn.clicked.connect(self.take_screenshot)
        btn_row.addWidget(self.capture_btn)

        self.copy_btn = QPushButton("📋  Copy")
        self.copy_btn.setObjectName("SecondaryBtn")
        self.copy_btn.clicked.connect(self.copy_response)
        self.copy_btn.setFixedWidth(80)
        btn_row.addWidget(self.copy_btn)

        container_layout.addLayout(btn_row)

        # Resize grip
        grip = QSizeGrip(self)
        grip.setObjectName("SizeGrip")
        grip_layout = QHBoxLayout()
        grip_layout.addStretch()
        grip_layout.addWidget(grip)
        grip_layout.setContentsMargins(0, 0, 2, 2)
        container_layout.addLayout(grip_layout)

        # Apply stylesheet
        self.setStyleSheet(STYLESHEET)

        # Opacity
        self.setWindowOpacity(self.settings.get("opacity", 90) / 100.0)

    def eventFilter(self, obj, event):
        if obj is self.question_input and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            is_enter = key in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            if is_enter:
                # Keep multiline when Shift is held.
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    return False
                # Prevent Enter from inserting a newline; send the question instead.
                self.take_screenshot()
                return True
        return super().eventFilter(obj, event)

    # ------ Font Size ------
    def _calc_font_size(self):
        w = self.width()
        # 13px at 520, 15px at 700
        t = max(0.0, min(1.0, (w - 520) / (700 - 520)))
        return round(13 + t * 2, 1)

    # ------ Tray ------
    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        # Use a simple built-in icon
        pixmap = QPixmap(16, 16)
        pixmap.fill(QColor(COL_ACCENT))
        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("AI Overlay")

        tray_menu = QMenu()
        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self._show_window)
        tray_menu.addAction(show_action)

        capture_action = QAction("Capture Screen", self)
        capture_action.triggered.connect(self.take_screenshot)
        tray_menu.addAction(capture_action)

        tray_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._tray_clicked)
        self.tray_icon.show()

    def _show_window(self):
        self.show()
        self.activateWindow()

    def _tray_clicked(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._show_window()

    def _quit_app(self):
        self.settings["window_x"] = self.pos().x()
        self.settings["window_y"] = self.pos().y()
        save_settings(self.settings)
        keyboard.unhook_all()
        self.tray_icon.hide()
        QApplication.quit()

    # ------ Fade In ------
    def fade_in(self):
        self.setWindowOpacity(0.0)
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(400)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(self.settings.get("opacity", 90) / 100.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start()

    # ------ Hotkeys ------
    def setup_hotkeys(self):
        self.capture_signal.connect(self.take_screenshot)
        self.ghost_signal.connect(self.toggle_ghost)
        self.scroll_up_signal.connect(self._scroll_up)
        self.scroll_down_signal.connect(self._scroll_down)
        keyboard.add_hotkey('ctrl+shift+z', self._emit_capture, suppress=True)
        keyboard.add_hotkey('ctrl+shift+g', self._emit_ghost, suppress=True)
        keyboard.add_hotkey('alt+up', self._scroll_up, suppress=True)
        keyboard.add_hotkey('alt+down', self._scroll_down, suppress=True)

    def _emit_capture(self):
        self.capture_signal.emit()

    def _emit_ghost(self):
        self.ghost_signal.emit()

    def _scroll_up(self):
        if self.stack.currentIndex() == 0:
            self.web_view.page().runJavaScript("window.scrollBy(0, -50)")
        elif self.stack.currentIndex() == 1:
            self.thinking_view.page().runJavaScript("window.scrollBy(0, -50)")

    def _scroll_down(self):
        if self.stack.currentIndex() == 0:
            self.web_view.page().runJavaScript("window.scrollBy(0, 50)")
        elif self.stack.currentIndex() == 1:
            self.thinking_view.page().runJavaScript("window.scrollBy(0, 50)")

    # ------ Stealth ------
    def setup_stealth(self):
        QTimer.singleShot(100, self._apply_stealth)

    def _apply_stealth(self):
        try:
            hwnd = int(self.winId())
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11)
        except Exception:
            pass

    # ------ Ghost Mode ------
    def toggle_ghost(self):
        self._ghost_mode = not self._ghost_mode
        try:
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_LAYERED = 0x00080000

            user32 = ctypes.windll.user32
            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

            if self._ghost_mode:
                ex_style |= WS_EX_TRANSPARENT | WS_EX_LAYERED
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
                self.container.setObjectName("GlassContainerGhost")
                self.title_bar.ghost_btn.setObjectName("GhostBtnActive")
                self.info_label.setText("  👻 Ghost Mode ON — Ctrl+Shift+G to disable")
            else:
                ex_style &= ~WS_EX_TRANSPARENT
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
                self.container.setObjectName("GlassContainer")
                self.title_bar.ghost_btn.setObjectName("TitleBtn")
                self.info_label.setText("  Ghost Mode OFF — Interactive")

            # Force style refresh
            self.setStyleSheet(STYLESHEET)
            # Re-apply stealth after flag change
            QTimer.singleShot(100, self._apply_stealth)

        except Exception as e:
            self.info_label.setText(f"  Ghost mode error: {e}")

    # ------ Tab Switching ------
    def switch_tab(self, idx):
        self.title_bar.set_active_tab(idx)
        self.stack.setCurrentIndex(idx)

    # ------ Mode UI ------
    def update_mode_ui(self):
        is_question = self.settings.get("mode") == "Type a question"
        self.question_input.setVisible(is_question)
        self.capture_btn.setText("💬  Ask Question" if is_question else "📷  Capture Screen")

    # ------ Thinking Placeholder ------
    def _get_thinking_placeholder(self):
        t = build_html_template(self._current_font_size)
        return t.replace("__CONTENT__", '<p class="placeholder">🧠 Brain analysis will appear here after capture</p>')

    # ------ Screenshot / Capture ------
    def take_screenshot(self):
        if not self.capture_btn.isEnabled():
            self.info_label.setText("  Please wait — generating answer...")
            return

        api_key = self.settings.get("api_key", "").strip()
        if not api_key:
            t = build_html_template(self._current_font_size)
            error_html = f'<p style="color:{COL_RED}; text-align:center; padding:30px;">⚠️ No API key set.<br>Open Settings tab and paste your Gemini API key.</p>'
            self.web_view.setHtml(t.replace("__CONTENT__", error_html))
            return

        mode = self.settings.get("mode", "Screenshot")
        model_name = self.settings.get("model", "gemini-2.5-flash")
        ctx_text = self.settings.get("context_text", "")
        ctx_file = self.settings.get("context_file_path", "")

        self.capture_btn.setEnabled(False)
        self._capture_start_time = time.time()
        self._stream_text = ""
        self._brain_text = ""

        if mode == "Type a question":
            # Type-a-question mode: single AI call (no brain/body split)
            self.switch_tab(0)
            question = self.question_input.toPlainText().strip()
            if not question:
                self.capture_btn.setEnabled(True)
                return
            self.info_label.setText("  Thinking...")
            self.web_view.setHtml(get_loading_html(self._current_font_size, "Thinking..."))
            QApplication.processEvents()

            self.worker = GeminiWorker(
                api_key, model_name, image_bytes=None, prompt=question,
                context_text=ctx_text, context_file_path=ctx_file
            )
            self.worker.chunk_received.connect(self._on_body_chunk)
            self.worker.success_signal.connect(self._on_body_success)
            self.worker.error.connect(self._on_api_error)
            self.worker.start()
        else:
            # ====== BRAIN-BODY PIPELINE ======
            # Switch to Thinking tab to show brain analysis
            self.switch_tab(1)
            self.info_label.setText("  🧠 Brain analyzing screenshot...")
            self.thinking_view.setHtml(get_loading_html(self._current_font_size, "🧠 Brain is analyzing the problem..."))
            self.web_view.setHtml(get_loading_html(self._current_font_size, "Waiting for Brain..."))
            QApplication.processEvents()

            # Capture and compress screenshot
            screen = QApplication.primaryScreen()
            pixmap = screen.grabWindow(0)
            max_w = 1280
            if pixmap.width() > max_w:
                ratio = max_w / pixmap.width()
                new_h = int(pixmap.height() * ratio)
                pixmap = pixmap.scaled(
                    max_w,
                    new_h,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )

            # Encode directly to JPEG from QPixmap to avoid PNG + PIL roundtrip.
            try:
                jpeg_buf = QBuffer()
                jpeg_buf.open(QIODevice.OpenModeFlag.WriteOnly)
                writer = QImageWriter(jpeg_buf, b"JPEG")
                writer.setQuality(60)  # 0-100
                ok = writer.write(pixmap.toImage())
                jpeg_buf.close()
                data = jpeg_buf.data()
                # Basic sanity check: if encoding failed, don't send empty bytes to the model.
                if not ok or data is None or len(data) < 1000:
                    raise RuntimeError("Screenshot JPEG encoding failed (empty/invalid image bytes).")
                self._captured_image_bytes = bytes(data)
            except Exception as e:
                self._captured_image_bytes = b""
                self._on_api_error(f"Screenshot encoding error: {e}")
                return

            # === STAGE 1: BRAIN — Analyze and plan steps ===
            brain_prompt = (
                "You are the BRAIN. Look at this screenshot and identify the main problem, equation, or question. "
                "If there is NO obvious problem, math equation, or specific question to solve, output exactly: NO_PROBLEM_FOUND. "
                "Otherwise, output ONLY a short, numbered list of steps to solve it. "
                "Do NOT compute or solve anything — just describe the exact procedure/formula to use. "
                "Be concise. Example for a quadratic: "
                "1. Identify a, b, c from standard form ax²+bx+c=0\n"
                "2. Apply quadratic formula x=(-b±√(b²-4ac))/(2a)\n"
                "3. Compute discriminant b²-4ac\n"
                "4. Find both roots"
            )

            self.brain_worker = GeminiWorker(
                api_key, model_name, image_bytes=self._captured_image_bytes, prompt=brain_prompt,
                context_text=ctx_text, context_file_path=ctx_file
            )
            self.brain_worker.chunk_received.connect(self._on_brain_chunk)
            self.brain_worker.success_signal.connect(self._on_brain_done)
            self.brain_worker.error.connect(self._on_api_error)
            self.brain_worker.start()

    # ------ BRAIN callbacks ------
    def _on_brain_chunk(self, text):
        """Stream brain's analysis to the Thinking tab."""
        self._brain_text = text
        self._pending_brain_render = True
        self.info_label.setText(f"  🧠 Brain planning... ({len(text.split())} words)")

    def _on_brain_done(self, brain_steps):
        """Brain finished — now start the Body with the steps."""
        self._brain_text = brain_steps
        self._pending_brain_render = False
        elapsed_brain = time.time() - self._capture_start_time
        meta = f"Brain done in {elapsed_brain:.1f}s"
        html = markdown_to_html(brain_steps, self._current_font_size, meta=meta)
        self.thinking_view.setHtml(html)

        # Switch to assistant tab for the body's output or error message
        self.switch_tab(0)

        # Check if Brain found a problem
        if "NO_PROBLEM_FOUND" in brain_steps.strip():
            msg = "I didn't detect a specific problem, equation, or question in that screenshot. Try switching Settings to **'Type a question'** to ask something specific about it."
            html_msg = markdown_to_html(msg, self._current_font_size, meta="No problem detected")
            self.web_view.setHtml(html_msg)
            self.info_label.setText("  Done — Ready for next capture")
            self.capture_btn.setEnabled(True)
            return

        self.info_label.setText("  ⚡ Body computing answer...")
        self.web_view.setHtml(get_loading_html(self._current_font_size, "⚡ Body is computing..."))
        QApplication.processEvents()

        # === STAGE 2: BODY — Execute the steps ===
        api_key = self.settings.get("api_key", "").strip()
        model_name = self.settings.get("model", "gemini-2.5-flash")

        body_prompt = (
            f"You are the BODY. Follow these steps to solve the problem shown in the screenshot:\n\n"
            f"{brain_steps}\n\n"
            f"Extract the exact numbers/values from the screenshot. "
            f"Perform ALL calculations yourself based on the Brain's generic steps. Do not just repeat the steps. "
            f"Show your step-by-step mathematical work clearly. "
            f"Give the final computed answer. "
            f"Use block LaTeX math notation for major equations: $$ equation $$"
        )

        self.body_worker = GeminiWorker(
            api_key, model_name, image_bytes=self._captured_image_bytes, prompt=body_prompt,
            context_text=ctx_text, context_file_path=ctx_file
        )
        self.body_worker.chunk_received.connect(self._on_body_chunk)
        self.body_worker.success_signal.connect(self._on_body_success)
        self.body_worker.error.connect(self._on_api_error)
        self.body_worker.start()

    # ------ BODY callbacks ------
    def _on_body_chunk(self, text):
        """Stream body's computation to the Assistant tab."""
        self._stream_text = text
        self._pending_body_render = True
        self.info_label.setText(f"  ⚡ Computing... ({len(text.split())} words)")

    def _on_body_success(self, text):
        """Body finished — show final result."""
        self._last_response_text = text
        self._pending_body_render = False
        elapsed = time.time() - self._capture_start_time
        word_count = len(text.split())
        meta = f"{word_count} words · {elapsed:.1f}s (Brain+Body)"
        html = markdown_to_html(text, self._current_font_size, meta=meta)
        self.web_view.setHtml(html)
        self.info_label.setText("  ✅ Done — Ready for next capture")
        self.capture_btn.setEnabled(True)
        if hasattr(self, '_stop_pulse'):
            self._stop_pulse()

    def _on_api_error(self, error_msg):
        self._last_response_text = f"Error: {error_msg}"
        self._pending_body_render = False
        self._pending_brain_render = False
        t = build_html_template(self._current_font_size)
        error_html = f'<p style="color:{COL_RED};"><strong>Error:</strong></p><p>{error_msg}</p>'
        self.web_view.setHtml(t.replace("__CONTENT__", error_html))
        self.info_label.setText("  Request failed")
        self.capture_btn.setEnabled(True)
        if hasattr(self, '_stop_pulse'):
            self._stop_pulse()

    # ------ Render Debounce Queue ------
    def _process_render_queue(self):
        if self._pending_brain_render:
            new_len = len(self._brain_text or "")
            if (new_len - self._last_brain_render_len) >= self._render_min_delta_chars:
                self._pending_brain_render = False
                try:
                    html = markdown_to_html(self._brain_text, self._current_font_size)
                    self.thinking_view.setHtml(html)
                    self._last_brain_render_len = new_len
                except Exception:
                    # If WebEngine/HTML rendering fails, don't kill the whole app.
                    self._pending_brain_render = False
                    self.info_label.setText("  Render error (brain)")

        if self._pending_body_render:
            new_len = len(self._stream_text or "")
            if (new_len - self._last_body_render_len) >= self._render_min_delta_chars:
                self._pending_body_render = False
                try:
                    html = markdown_to_html(self._stream_text, self._current_font_size)
                    self.web_view.setHtml(html)
                    self._last_body_render_len = new_len
                except Exception:
                    self._pending_body_render = False
                    self.info_label.setText("  Render error (body)")

    # ------ Copy ------
    def copy_response(self):
        if self._last_response_text:
            QApplication.clipboard().setText(self._last_response_text)
            self.info_label.setText("  ✓ Copied to clipboard!")
            QTimer.singleShot(2000, lambda: self.info_label.setText("  Ready"))

    # ------ Resize ------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        new_fs = self._calc_font_size()
        if abs(new_fs - self._current_font_size) >= 0.5:
            self._current_font_size = new_fs

    # ------ Close ------
    def closeEvent(self, event):
        self.settings["window_x"] = self.pos().x()
        self.settings["window_y"] = self.pos().y()
        save_settings(self.settings)
        keyboard.unhook_all()
        self.tray_icon.hide()
        event.accept()


# ==========================================
# STYLESHEET
# ==========================================
STYLESHEET = f"""
/* Main Container */
#GlassContainer {{
    background-color: {COL_BG};
    border-radius: 12px;
    border: 1px solid {COL_BORDER};
}}
#GlassContainerGhost {{
    background-color: {COL_BG};
    border-radius: 12px;
    border: 1px solid rgba(120, 120, 120, 0.4);
}}
#AssistantPage {{
    background: transparent;
}}

/* Title Bar */
#TitleBar {{
    background: {COL_BG};
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    border-bottom: 1px solid {COL_BORDER};
}}
#DragHandle {{
    color: {COL_TEXT2};
    font-size: 12px;
    background: transparent;
}}
#TabBtn {{
    background: transparent;
    border: none;
    border-radius: 8px;
    color: {COL_TEXT2};
    font-size: 12px;
    font-weight: 600;
    padding: 6px 14px;
}}
#TabBtn:checked {{
    background: rgba(108, 99, 255, 0.15);
    color: {COL_ACCENT};
}}
#TabBtn:hover {{
    background: rgba(255, 255, 255, 0.06);
    color: {COL_TEXT};
}}
#TitleBtn {{
    background: rgba(255, 255, 255, 0.04);
    border: none;
    border-radius: 8px;
    color: {COL_TEXT2};
    font-size: 14px;
    padding: 0;
}}
#TitleBtn:hover {{
    background: rgba(255, 255, 255, 0.1);
    color: {COL_TEXT};
}}
#GhostBtnActive {{
    background: rgba(108, 99, 255, 0.25);
    border: 1px solid {COL_ACCENT};
    border-radius: 8px;
    color: {COL_ACCENT};
    font-size: 14px;
    padding: 0;
}}
#CloseBtn {{
    background: rgba(255, 255, 255, 0.04);
    border: none;
    border-radius: 8px;
    color: {COL_TEXT2};
    font-size: 14px;
    padding: 0;
}}
#CloseBtn:hover {{
    background: rgba(255, 80, 80, 0.6);
    color: #ffffff;
}}

/* Status Label */
#StatusLabel {{
    color: {COL_TEXT2};
    font-size: 11px;
    background: transparent;
    padding-left: 4px;
}}

/* Stacked Area */
#StackedArea {{
    background: transparent;
}}

/* Response View */
#ResponseWrapper {{
    background: transparent;
    border-left: 2px solid {COL_ACCENT};
    margin-left: 10px;
}}
#ResponseView {{
    background: transparent;
    border: none;
}}

/* Thinking Tab */
#ThinkingPage {{
    background: transparent;
}}
#ThinkingWrapper {{
    background: transparent;
    border-left: 2px solid #F5A623;
    margin-left: 10px;
}}

/* Question Input */
#QuestionInput {{
    background-color: {COL_SURFACE};
    border: 1px solid {COL_BORDER};
    border-radius: 8px;
    color: {COL_TEXT};
    font-size: 13px;
    padding: 6px 10px;
    margin: 4px 12px;
    font-family: 'Segoe UI', sans-serif;
}}
#QuestionInput:focus {{
    border: 1px solid {COL_ACCENT};
}}

/* Shortcuts Bar */
#ShortcutsBar {{
    color: {COL_TEXT2};
    font-size: 10px;
    background: {COL_SURFACE};
    border-top: 1px solid {COL_BORDER};
    padding-left: 12px;
    font-family: 'Consolas', 'Cascadia Code', monospace;
}}

/* Primary Button */
#PrimaryBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {COL_ACCENT}, stop:1 {COL_ACCENT2});
    color: #ffffff;
    border: none;
    border-radius: 12px;
    padding: 10px 16px;
    font-weight: 700;
    font-size: 13px;
}}
#PrimaryBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7B73FF, stop:1 #B89CFA);
}}
#PrimaryBtn:pressed {{
    background: {COL_ACCENT};
}}
#PrimaryBtn:disabled {{
    background: rgba(108, 99, 255, 0.4);
    color: {COL_TEXT2};
}}

/* Secondary Button */
#SecondaryBtn {{
    background: {COL_SURFACE};
    color: {COL_TEXT2};
    border: 1px solid {COL_BORDER};
    border-radius: 12px;
    padding: 10px 8px;
    font-size: 12px;
}}
#SecondaryBtn:hover {{
    background: rgba(255, 255, 255, 0.08);
    color: {COL_TEXT};
}}

/* Settings Tab */
#SettingsTab, #SettingsInner, #SettingsScroll {{
    background: transparent;
    border: none;
}}
#SectionHeader {{
    color: {COL_ACCENT};
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
    background: transparent;
    padding: 0;
}}
#SettingsRow {{
    background: {COL_SURFACE};
    border: 1px solid {COL_BORDER};
    border-radius: 10px;
    padding: 4px 12px;
}}
#SettingsLabel {{
    color: {COL_TEXT};
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}}
#SettingsValueLabel {{
    color: {COL_TEXT2};
    font-size: 11px;
    background: transparent;
}}
#SettingsSlider::groove:horizontal {{
    height: 4px;
    background: {COL_BORDER};
    border-radius: 2px;
}}
#SettingsSlider::handle:horizontal {{
    background: {COL_ACCENT};
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
#SettingsSlider::sub-page:horizontal {{
    background: {COL_ACCENT};
    border-radius: 2px;
}}
#PresetBtn {{
    background: {COL_SURFACE};
    color: {COL_TEXT2};
    border: 1px solid {COL_BORDER};
    border-radius: 8px;
    padding: 5px 14px;
    font-size: 11px;
    font-weight: 600;
}}
#PresetBtn:checked {{
    background: rgba(108, 99, 255, 0.2);
    color: {COL_ACCENT};
    border: 1px solid {COL_ACCENT};
}}
#PresetBtn:hover {{
    background: rgba(255, 255, 255, 0.06);
}}
#SettingsInput {{
    background-color: {COL_SURFACE};
    border: 1px solid {COL_BORDER};
    border-radius: 8px;
    color: {COL_TEXT};
    font-size: 12px;
    padding: 6px 10px;
    font-family: 'Consolas', monospace;
}}
#SettingsInput:focus {{
    border: 1px solid {COL_ACCENT};
}}
#SettingsCombo {{
    background-color: {COL_SURFACE};
    border: 1px solid {COL_BORDER};
    border-radius: 8px;
    color: {COL_TEXT};
    padding: 5px 10px;
    font-size: 12px;
}}
#SettingsCombo:hover {{
    border: 1px solid rgba(108, 99, 255, 0.5);
}}
#SettingsCombo QAbstractItemView {{
    background-color: {COL_SURFACE};
    color: {COL_TEXT};
    border: 1px solid {COL_BORDER};
    selection-background-color: rgba(108, 99, 255, 0.3);
    outline: none;
}}
#ShortcutsList {{
    background: {COL_SURFACE};
    border: 1px solid {COL_BORDER};
    border-radius: 8px;
    padding: 10px 14px;
    color: {COL_TEXT2};
    font-family: 'Segoe UI', sans-serif;
    font-size: 11px;
    line-height: 1.6;
}}
#SaveBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {COL_ACCENT}, stop:1 {COL_ACCENT2});
    color: #ffffff;
    border: none;
    border-radius: 12px;
    padding: 12px 20px;
    font-weight: 700;
    font-size: 13px;
    margin-top: 12px;
}}
#SaveBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7B73FF, stop:1 #B89CFA);
}}

/* Size Grip */
#SizeGrip {{
    background: transparent;
    width: 14px;
    height: 14px;
}}
"""


# ==========================================
# ENTRY POINT
# ==========================================
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = OverlayApp()
    window.show()
    sys.exit(app.exec())
