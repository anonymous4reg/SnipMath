打包命令（Windows CMD，推荐 onedir，PyTorch 更稳定）：
pyinstaller UniMERNetDesktop.spec --noconfirm
提示：exe 图标在 Windows 需要 .ico 格式。若要让 SnipMath.exe 使用图标，放置 icon_int.ico 于项目根目录（同时 icon_int.png 会作为窗口图标被一并打包）。

macOS/Linux（bash，多行续行）：
pyinstaller unimernet_desktop.py \
  --name UniMERNetDesktop \
  --windowed \
  --onefile \
  --noconfirm \
  --collect-all PyQt6 \
  --collect-all PyQt6.QtWebEngineCore \
  --collect-all PyQt6.QtWebEngineWidgets \
  --add-data "configs:configs" \
  --add-data "unimernet/configs:unimernet/configs" \
  --add-data "es5:es5"
