import sys
import os
import argparse
import html as html_lib
import subprocess
from pathlib import Path

def _prepare_windows_torch_dll_search_path():
    if sys.platform != "win32":
        return
    if not (getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")):
        return

    base = Path(sys._MEIPASS)
    candidates = [
        base,
        base / "torch" / "lib",
        base / "torchvision",
        base / "torchvision" / "lib",
    ]
    for p in candidates:
        if not p.exists():
            continue
        try:
            os.add_dll_directory(str(p))
        except Exception:
            pass
        os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")


_prepare_windows_torch_dll_search_path()

try:
    import torch
    _TORCH_IMPORT_ERROR = None
except Exception as _e:
    torch = None
    _TORCH_IMPORT_ERROR = str(_e)
import pyperclip
import io
from PIL import Image
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QComboBox, QTextEdit, QProgressBar, 
    QFileDialog, QSplitter, QStatusBar, QFrame, QDialog, QFormLayout, QKeySequenceEdit, QDialogButtonBox, QPlainTextEdit
)
from PyQt6.QtGui import QPixmap, QImage, QIcon, QShortcut, QKeySequence, QPainter, QColor, QPen, QDesktopServices, QCursor
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QThread, QBuffer, QIODevice, QRect, QTimer, QUrl, QSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView

def _get_internal_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def _get_external_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return _get_internal_root()


INTERNAL_ROOT = _get_internal_root()
EXTERNAL_ROOT = _get_external_root()
MODELS_ROOT = Path(os.environ.get("UNIMERNET_MODELS_DIR", str(EXTERNAL_ROOT / "models"))).expanduser()

sys.path.insert(0, str(INTERNAL_ROOT))

def _find_app_icon() -> Path | None:
    candidates = [
        INTERNAL_ROOT / "icon_int.png",
        EXTERNAL_ROOT / "icon_int.png",
        INTERNAL_ROOT / "icon_int.png" / "icon_int.png",
        EXTERNAL_ROOT / "icon_int.png" / "icon_int.png",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None

class InferenceThread(QThread):
    """Worker thread for running model inference without freezing the UI."""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    progress = pyqtSignal(int)

    def __init__(self, model, processor, image, device):
        super().__init__()
        self.model = model
        self.processor = processor
        self.image = image
        self.device = device

    def run(self):
        try:
            self.progress.emit(20)
            processed_image = self.processor(self.image).unsqueeze(0).to(self.device)
            self.progress.emit(50)
            with torch.no_grad():
                output = self.model.generate({"image": processed_image})
            self.progress.emit(90)
            prediction = output["pred_str"][0]
            self.finished.emit(prediction)
        except Exception as e:
            self.error.emit(str(e))

class SnippingTool(QWidget):
    """A more robust snipping tool that captures a full screenshot first."""
    snippet_captured = pyqtSignal(Image.Image)
    snipping_finished = pyqtSignal()

    def __init__(self, dim_opacity: int = 100):
        super().__init__()
        self.dim_opacity = dim_opacity
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.fullscreen_pixmap = screen.grabWindow(0)
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setGeometry(screen.geometry())
        self.start_point = None
        self.end_point = None
        self.is_selecting = False
        self._finished = False
        self.show()

    def _finish(self):
        if self._finished:
            return
        self._finished = True
        self.snipping_finished.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.fullscreen_pixmap)
        
        if self.dim_opacity > 0:
            painter.fillRect(self.rect(), QColor(0, 0, 0, self.dim_opacity))

        if self.is_selecting and self.start_point and self.end_point:
            selection_rect = self.get_rect()
            painter.save()
            painter.setClipRect(selection_rect)
            painter.drawPixmap(self.rect(), self.fullscreen_pixmap)
            painter.restore()
            # Draw selection rectangle border
            painter.setPen(QPen(QColor(255, 165, 0), 2))
            painter.drawRect(selection_rect)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_point = event.pos()
            self.end_point = event.pos()
            self.is_selecting = True

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = False
            self.hide()
            self.capture_snippet()
            self._finish()
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._finish()
            self.close()
            return
        super().keyPressEvent(event)

    def get_rect(self):
        return QRect(self.start_point, self.end_point).normalized()

    def capture_snippet(self):
        rect = self.get_rect()
        if rect.isNull() or rect.width() <= 0 or rect.height() <= 0:
            return

        qimg = self.fullscreen_pixmap.toImage()
        widget_w = max(1, self.width())
        widget_h = max(1, self.height())
        scale_x = qimg.width() / widget_w
        scale_y = qimg.height() / widget_h

        src_x = int(rect.x() * scale_x)
        src_y = int(rect.y() * scale_y)
        src_w = int(rect.width() * scale_x)
        src_h = int(rect.height() * scale_y)
        src_rect = QRect(src_x, src_y, src_w, src_h).intersected(QRect(0, 0, qimg.width(), qimg.height()))
        if src_rect.isNull() or src_rect.width() <= 0 or src_rect.height() <= 0:
            return

        snippet_qimg = qimg.copy(src_rect)
        
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        snippet_qimg.save(buffer, "PNG")
        pil_img = Image.open(io.BytesIO(buffer.data()))
        self.snippet_captured.emit(pil_img)

class UniMERNetDesktop(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SnipMath")
        icon_path = _find_app_icon()
        if icon_path is not None:
            icon = QIcon(str(icon_path))
            self.setWindowIcon(icon)
            QApplication.setWindowIcon(icon)
        self.setMinimumSize(1000, 800)
        
        self.device = torch.device("cuda" if (torch and torch.cuda.is_available()) else "cpu") if torch else "cpu"
        self.model = None
        self.processor = None
        self.current_image = None
        self.last_render_mode = None
        self.last_render_hint = None
        self.settings = QSettings("SnipMath", "SnipMath")
        self.shortcut_upload = None
        self.shortcut_snip = None
        self.model_help_shown = False
        
        self.init_ui()
        self.setup_shortcuts()
        QTimer.singleShot(0, self.auto_load_model)
        if _TORCH_IMPORT_ERROR:
            QTimer.singleShot(0, self.show_torch_error_dialog)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        control_layout = QHBoxLayout()
        self.model_selector = QComboBox()
        self.model_selector.addItems(["base", "small", "tiny"])
        self.model_selector.setFixedWidth(120)
        control_layout.addWidget(QLabel("模型:"))
        control_layout.addWidget(self.model_selector)

        self.btn_load = QPushButton("加载模型")
        self.btn_load.clicked.connect(self.load_model)
        control_layout.addWidget(self.btn_load)
        control_layout.addStretch()

        self.btn_upload = QPushButton("上传图片")
        self.btn_upload.clicked.connect(self.upload_image)
        control_layout.addWidget(self.btn_upload)

        self.btn_snip = QPushButton("截图识别")
        self.btn_snip.clicked.connect(self.start_snipping)
        control_layout.addWidget(self.btn_snip)

        self.btn_paste = QPushButton("粘贴图片 (Cmd+V)")
        self.btn_paste.clicked.connect(self.paste_from_clipboard)
        control_layout.addWidget(self.btn_paste)

        self.btn_hotkeys = QPushButton("快捷键")
        self.btn_hotkeys.clicked.connect(self.open_hotkey_settings)
        control_layout.addWidget(self.btn_hotkeys)
        main_layout.addLayout(control_layout)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.image_display = QLabel("请上传或粘贴公式图片")
        self.image_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_display.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Sunken)
        self.image_display.setMinimumHeight(200)
        self.image_display.setStyleSheet("background-color: #f0f0f0; border: 2px dashed #aaa;")
        splitter.addWidget(self.image_display)

        render_container = QWidget()
        render_layout = QVBoxLayout(render_container)
        render_layout.addWidget(QLabel("渲染预览:"))
        self.render_view = QWebEngineView()
        self.render_view.setMinimumHeight(200)
        render_layout.addWidget(self.render_view)
        splitter.addWidget(render_container)

        output_container = QWidget()
        output_layout = QVBoxLayout(output_container)
        output_layout.addWidget(QLabel("LaTeX 代码:"))
        self.text_output = QTextEdit()
        self.text_output.setPlaceholderText("识别结果将显示在这里...")
        output_layout.addWidget(self.text_output)
        
        btn_layout = QHBoxLayout()
        self.btn_copy = QPushButton("拷贝 LaTeX")
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        btn_layout.addWidget(self.btn_copy)
        
        self.btn_recognize = QPushButton("开始识别")
        self.btn_recognize.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        self.btn_recognize.clicked.connect(self.run_inference)
        btn_layout.addWidget(self.btn_recognize)
        output_layout.addLayout(btn_layout)
        splitter.addWidget(output_container)
        main_layout.addWidget(splitter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def setup_shortcuts(self):
        shortcut_paste = QShortcut(QKeySequence("Meta+V" if sys.platform == "darwin" else "Ctrl+V"), self)
        shortcut_paste.activated.connect(self.paste_from_clipboard)
        self.apply_hotkeys_from_settings()

    def apply_hotkeys_from_settings(self):
        default_upload = "Meta+O" if sys.platform == "darwin" else "Ctrl+O"
        default_snip = "Meta+Shift+S" if sys.platform == "darwin" else "Ctrl+Shift+S"

        upload_seq = self.settings.value("hotkeys/upload", default_upload, type=str)
        snip_seq = self.settings.value("hotkeys/snipping", default_snip, type=str)

        if self.shortcut_upload is not None:
            self.shortcut_upload.setParent(None)
            self.shortcut_upload = None
        if self.shortcut_snip is not None:
            self.shortcut_snip.setParent(None)
            self.shortcut_snip = None

        if upload_seq:
            self.shortcut_upload = QShortcut(QKeySequence(upload_seq), self)
            self.shortcut_upload.activated.connect(self.upload_image)
        if snip_seq:
            self.shortcut_snip = QShortcut(QKeySequence(snip_seq), self)
            self.shortcut_snip.activated.connect(self.start_snipping)

    def open_hotkey_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("快捷键设置")
        layout = QFormLayout(dialog)

        default_upload = "Meta+O" if sys.platform == "darwin" else "Ctrl+O"
        default_snip = "Meta+Shift+S" if sys.platform == "darwin" else "Ctrl+Shift+S"

        upload_seq = self.settings.value("hotkeys/upload", default_upload, type=str)
        snip_seq = self.settings.value("hotkeys/snipping", default_snip, type=str)

        upload_edit = QKeySequenceEdit(QKeySequence(upload_seq), dialog)
        snip_edit = QKeySequenceEdit(QKeySequence(snip_seq), dialog)

        layout.addRow("上传图片：", upload_edit)
        layout.addRow("截图识别：", snip_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dialog)
        layout.addRow(buttons)

        def on_accept():
            new_upload = upload_edit.keySequence().toString()
            new_snip = snip_edit.keySequence().toString()
            self.settings.setValue("hotkeys/upload", new_upload)
            self.settings.setValue("hotkeys/snipping", new_snip)
            self.apply_hotkeys_from_settings()
            dialog.accept()

        buttons.accepted.connect(on_accept)
        buttons.rejected.connect(dialog.reject)
        dialog.exec()

    def load_model(self):
        model_type = self.model_selector.currentText()
        self._load_model_type(model_type, is_auto=False)

    def auto_load_model(self):
        if _TORCH_IMPORT_ERROR:
            self.status_bar.showMessage("Torch 加载失败")
            self.show_torch_error_dialog()
            return
        if self.model is not None and self.processor is not None:
            return

        self.status_bar.showMessage("正在自动加载模型，请稍等...")
        QApplication.processEvents()

        errors = []
        for model_type in ["base", "small", "tiny"]:
            self.model_selector.setCurrentText(model_type)
            ok, err = self._load_model_type(model_type, is_auto=True)
            if ok:
                self.status_bar.showMessage(f"自动加载完成: {model_type} ({self.device})")
                return
            if err:
                errors.append(f"{model_type}: {err}")

        if errors:
            self.status_bar.showMessage("自动加载模型失败: " + " | ".join(errors))
            self.show_model_download_dialog(errors)
        else:
            self.status_bar.showMessage("自动加载模型失败: 未找到可用模型文件")
            self.show_model_download_dialog([])

    def _load_model_type(self, model_type: str, is_auto: bool = False):
        if _TORCH_IMPORT_ERROR:
            return False, _TORCH_IMPORT_ERROR
        config_path = str(INTERNAL_ROOT / "configs" / "val" / f"unimernet_{model_type}.yaml")
        
        model_sub_dir = f"unimernet_{model_type}"
        model_file = f"unimernet_{model_type}.pth"
        model_dir = MODELS_ROOT / model_sub_dir
        model_path = model_dir / model_file

        if not os.path.exists(config_path):
            self.status_bar.showMessage(f"错误: 配置文件不存在 {config_path}")
            return False, f"配置文件不存在 {config_path}"
        if not model_path.exists():
            self.status_bar.showMessage(f"错误: 模型文件不存在 {model_path}")
            if not is_auto:
                self.show_model_download_dialog([f"{model_type}: 模型文件不存在 {model_path}"])
            return False, f"模型文件不存在 {model_path}"

        self.status_bar.showMessage("正在加载模型，请稍等...")
        self.btn_load.setEnabled(False)
        QApplication.processEvents()

        try:
            from unimernet.common.config import Config
            from unimernet.processors import load_processor
            import unimernet.tasks as tasks

            args = argparse.Namespace(cfg_path=config_path, options=None)
            cfg = Config(args)
            
            cfg.config.model.load_finetuned = True
            cfg.config.model.finetuned = str(model_path)
            cfg.config.model.load_pretrained = False # Ensure only one loading path is active
            
            if "model_config" in cfg.config.model:
                cfg.config.model.model_config.model_name = str(model_dir)
            if "tokenizer_config" in cfg.config.model:
                cfg.config.model.tokenizer_config.path = str(model_dir)

            task = tasks.setup_task(cfg)
            self.model = task.build_model(cfg).to(self.device)
            self.model.eval()
            
            self.processor = load_processor(
                "formula_image_eval",
                cfg.config.datasets.formula_rec_eval.vis_processor.eval,
            )
            if is_auto:
                self.status_bar.showMessage(f"自动加载成功: {model_type} ({self.device})")
            else:
                self.status_bar.showMessage(f"模型 {model_type} 加载成功 ({self.device})")
            return True, None
        except Exception as e:
            err = str(e)
            self.status_bar.showMessage(f"加载失败: {err}")
            if not is_auto:
                self.show_model_download_dialog([f"{model_type}: {err}"])
            return False, err
        finally:
            self.btn_load.setEnabled(True)

    def show_model_download_dialog(self, errors):
        if self.model_help_shown:
            return
        self.model_help_shown = True

        instructions = self.get_model_download_instructions()
        detail = ""
        if errors:
            detail = "当前错误信息：\n" + "\n".join(errors) + "\n\n"

        dialog = QDialog(self)
        dialog.setWindowTitle("模型未就绪")
        dialog.setMinimumSize(860, 560)
        layout = QVBoxLayout(dialog)

        title = QLabel(
            "未检测到可用模型文件，或模型加载失败。\n"
            "请参考 UniMERNet 官方仓库下载模型，并将 models 目录放在程序同级目录（或设置 UNIMERNET_MODELS_DIR）。"
        )
        title.setWordWrap(True)
        layout.addWidget(title)

        text = QPlainTextEdit(dialog)
        text.setReadOnly(True)
        text.setPlainText(detail + instructions)
        layout.addWidget(text)

        btn_row = QHBoxLayout()
        btn_open_site = QPushButton("打开官网")
        btn_open_site.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/opendatalab/UniMERNet")))
        btn_row.addWidget(btn_open_site)

        btn_open_models = QPushButton("打开 models 文件夹")
        btn_open_models.clicked.connect(self.open_models_folder)
        btn_row.addWidget(btn_open_models)

        btn_copy = QPushButton("复制命令")
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(instructions))
        btn_row.addWidget(btn_copy)

        btn_close = QPushButton("关闭")
        btn_close.clicked.connect(dialog.accept)
        btn_row.addWidget(btn_close)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        dialog.exec()

    def show_torch_error_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Torch 加载失败")
        dialog.setMinimumSize(720, 420)
        layout = QVBoxLayout(dialog)
        title = QLabel("当前环境未能加载 PyTorch。请按以下步骤检查并修复：")
        title.setWordWrap(True)
        layout.addWidget(title)
        text = QPlainTextEdit(dialog)
        text.setReadOnly(True)
        msg = []
        msg.append("错误信息：")
        msg.append(_TORCH_IMPORT_ERROR or "")
        msg.append("")
        msg.append("可能原因与修复：")
        msg.append("1）未安装 Visual C++ 2015–2022 运行库（x64）。请安装后重试。")
        msg.append("2）打包缺少 Torch/TorchVision 的动态库。请使用更新后的 .spec 并重新打包。")
        msg.append("3）如果目标机无 NVIDIA CUDA，请使用 CPU 版 PyTorch。")
        msg.append("")
        msg.append("重新打包建议：")
        msg.append("使用 UniMERNetDesktop.spec 并确保包含 torch/torchvision 的所有依赖。")
        text.setPlainText("\n".join(msg))
        layout.addWidget(text)
        btn = QPushButton("关闭", dialog)
        btn.clicked.connect(dialog.accept)
        layout.addWidget(btn)
        dialog.exec()

    def open_models_folder(self):
        try:
            MODELS_ROOT.mkdir(parents=True, exist_ok=True)
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(MODELS_ROOT)])
            elif sys.platform.startswith("win"):
                subprocess.Popen(["explorer", str(MODELS_ROOT)])
            else:
                subprocess.Popen(["xdg-open", str(MODELS_ROOT)])
        except Exception as e:
            self.status_bar.showMessage(f"打开文件夹失败: {e}")

    def get_model_download_instructions(self):
        models_dir = str(MODELS_ROOT)
        return (
            "项目主页：\n"
            "https://github.com/opendatalab/UniMERNet\n\n"
            "请参照以下命令下载模型（models 目录较大，建议放在程序外部）：\n\n"
            f"cd \"{models_dir}\"\n"
            "# Download the model and tokenizer individually or use git-lfs\n"
            "git lfs install\n"
            "git clone https://huggingface.co/wanderkid/unimernet_base   # 1.3GB\n"
            "git clone https://huggingface.co/wanderkid/unimernet_small  # 773MB\n"
            "git clone https://huggingface.co/wanderkid/unimernet_tiny   # 441MB\n\n"
            "# you can also download the model from ModelScope\n"
            "git clone https://www.modelscope.cn/wanderkid/unimernet_base.git\n"
            "git clone https://www.modelscope.cn/wanderkid/unimernet_small.git\n"
            "git clone https://www.modelscope.cn/wanderkid/unimernet_tiny.git\n"
        )

    def display_image(self, pil_img):
        self.current_image = pil_img.convert("RGB")
        data = pil_img.convert("RGBA").tobytes("raw", "RGBA")
        qim = QImage(data, pil_img.width, pil_img.height, QImage.Format.Format_RGBA8888)
        pixmap = QPixmap.fromImage(qim)
        scaled_pixmap = pixmap.scaled(self.image_display.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.image_display.setPixmap(scaled_pixmap)
        self.image_display.setText("")
        self.status_bar.showMessage("图片已加载")
        self.maybe_auto_recognize()

    def maybe_auto_recognize(self):
        if not all([self.model, self.processor, self.current_image]):
            return
        if not self.btn_recognize.isEnabled():
            return
        QTimer.singleShot(0, self.run_inference)

    def upload_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "选择公式图片", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            pil_img = Image.open(file_path)
            self.display_image(pil_img)

    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        mime_data = clipboard.mimeData()
        if mime_data.hasImage():
            qimage = mime_data.imageData()
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            qimage.save(buffer, "PNG")
            pil_img = Image.open(io.BytesIO(buffer.data()))
            self.display_image(pil_img)
            self.status_bar.showMessage("已从剪贴板粘贴图片")
        else:
            self.status_bar.showMessage("剪贴板中没有图片")

    def start_snipping(self):
        if sys.platform == "darwin":
            self._start_snipping_macos()
        else:
            self._start_snipping_windows()

    def _start_snipping_macos(self):
        self.status_bar.showMessage("请拖动选择截图区域...")
        self.hide()
        QApplication.processEvents()
        try:
            subprocess.run(["screencapture", "-i", "-c"], check=True)
            self.show()
            self.raise_()
            self.activateWindow()
            self.paste_from_clipboard()
        except subprocess.CalledProcessError:
            self.show()
            self.raise_()
            self.activateWindow()
            self.status_bar.showMessage("截图已取消")
        except FileNotFoundError:
            self.show()
            self.raise_()
            self.activateWindow()
            self.status_bar.showMessage("系统缺少 screencapture，切换为内置截图模式...")
            self.snipper = SnippingTool()
            self.snipper.snippet_captured.connect(self.display_image)

    def _start_snipping_windows(self):
        self.status_bar.showMessage("请拖动选择截图区域...")
        self._snip_prev_opacity = self.windowOpacity()
        self.setWindowOpacity(0.0)
        self.hide()
        QApplication.processEvents()

        def restore_window(*_):
            self.setWindowOpacity(self._snip_prev_opacity)
            self.show()
            self.raise_()
            self.activateWindow()

        def start_tool():
            self.snipper = SnippingTool(dim_opacity=0)
            self.snipper.snippet_captured.connect(self.display_image)
            self.snipper.snipping_finished.connect(restore_window)

        QTimer.singleShot(200, start_tool)

    def run_inference(self):
        if _TORCH_IMPORT_ERROR:
            self.status_bar.showMessage("当前环境未能加载 Torch")
            self.show_torch_error_dialog()
            return
        if not all([self.model, self.processor, self.current_image]):
            self.status_bar.showMessage("请先加载模型并准备好图片！")
            return

        self.btn_recognize.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.status_bar.showMessage("正在识别...")

        self.thread = InferenceThread(self.model, self.processor, self.current_image, self.device)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.finished.connect(self.on_inference_finished)
        self.thread.error.connect(self.on_inference_error)
        self.thread.start()

    def on_inference_finished(self, latex):
        self.text_output.setPlainText(latex)
        self.render_latex(latex)
        self.progress_bar.setValue(100)
        self.progress_bar.setVisible(False)
        self.btn_recognize.setEnabled(True)
        mode = self.last_render_mode or "未知"
        hint = self.last_render_hint
        if hint:
            self.status_bar.showMessage(f"识别完成 | 渲染: {mode} | {hint}")
        else:
            self.status_bar.showMessage(f"识别完成 | 渲染: {mode}")

    def on_inference_error(self, err_msg):
        self.status_bar.showMessage(f"识别出错: {err_msg}")
        self.progress_bar.setVisible(False)
        self.btn_recognize.setEnabled(True)

    def render_latex(self, latex):
        script_src, mode, hint = self._get_mathjax_script()
        self.last_render_mode = mode
        self.last_render_hint = hint

        escaped_latex = html_lib.escape(latex)
        html = f"""
        <html><head>
            <meta charset="utf-8">
            <style>body{{display:flex;justify-content:center;align-items:center;height:100vh;margin:0;background-color:white;}}#formula{{font-size:24px;}}</style>
            <script>
            window.MathJax = {{
              tex: {{
                inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],
                displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']]
              }}
            }};
            </script>
            <script id="MathJax-script" async src="{script_src}"></script>
        </head><body><div id="formula">\\[{escaped_latex}\\]</div></body></html>
        """
        self.render_view.setHtml(html, QUrl.fromLocalFile(str(INTERNAL_ROOT) + os.sep))

    def _get_mathjax_script(self):
        candidates = [
            EXTERNAL_ROOT / "es5" / "tex-chtml.js",
            INTERNAL_ROOT / "es5" / "tex-chtml.js",
        ]
        for entry in candidates:
            if entry.exists():
                return QUrl.fromLocalFile(str(entry)).toString(), "本地(MathJax)", None

        hint = f"未找到本地 MathJax：请将 MathJax 的 es5 文件夹放到 {str(EXTERNAL_ROOT / 'es5')}"
        return "https://cdnjs.cloudflare.com/ajax/libs/mathjax/3.2.2/es5/tex-chtml.js", "在线(MathJax CDN)", hint

    def copy_to_clipboard(self):
        text = self.text_output.toPlainText()
        if text:
            pyperclip.copy(text)
            self.status_bar.showMessage("已拷贝到剪贴板")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    icon_path = _find_app_icon()
    if icon_path is not None:
        app.setWindowIcon(QIcon(str(icon_path)))
    window = UniMERNetDesktop()
    window.show()
    sys.exit(app.exec())
