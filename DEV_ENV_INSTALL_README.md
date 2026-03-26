# UniMERNet公式识别工具 桌面版依赖安装说明（Conda 优先）

本文档介绍如何在 macOS（亦可参考用于 Linux）使用 conda 快速完成 UniMERNet 桌面版的依赖安装与环境配置，并提供一键复制命令块。

## 前置准备
- 已安装 Anaconda/Miniconda
- 已安装 Git LFS（下载大文件用）：
  - macOS：`brew install git-lfs`，然后执行 `git lfs install`
- 建议安装 Xcode Command Line Tools（macOS）：`xcode-select --install`

## 一键安装（推荐）
将以下命令整体复制到终端执行（适用于 macOS，使用 CPU/MPS）：

```bash
# ==== 创建并进入环境 ====
conda create -n unimernet python=3.10 -y
conda activate unimernet

# ==== 安装 PyTorch（macOS，CPU/MPS）====
python -m pip install --upgrade pip
pip install "torch>=2.2.2" "torchvision>=0.17.2"

# ==== 安装项目依赖（核心 + GUI）====
pip install omegaconf==2.3.0 matplotlib iopath timm==0.9.16 \
    opencv-python albumentations==1.4.4 fairscale ftfy==6.2.0 \
    transformers==4.42.4 wand webdataset rapidfuzz termcolor \
    pandas evaluate rich tabulate nltk \
    pypdfium2 pdf2image \
    PyQt6 PyQt6-WebEngine pillow pyperclip
```

说明：
- 如需 GPU（Linux/NVIDIA），请至 PyTorch 官网选择与你的 CUDA 版本匹配的安装命令。
- 若下载慢，可切换国内镜像。

## 手动分步安装

### 1. 创建并激活 conda 环境
```bash
conda create -n unimernet python=3.10 -y
conda activate unimernet
```

### 2. 安装 PyTorch
```bash
pip install --upgrade pip
pip install "torch>=2.2.2" "torchvision>=0.17.2"
```

### 3. 安装核心与 GUI 依赖
```bash
pip install omegaconf==2.3.0 matplotlib iopath timm==0.9.16 \
    opencv-python albumentations==1.4.4 fairscale ftfy==6.2.0 \
    transformers==4.42.4 wand webdataset rapidfuzz termcolor \
    pandas evaluate rich tabulate nltk \
    pypdfium2 pdf2image \
    PyQt6 PyQt6-WebEngine pillow pyperclip
```

可选（按需）：
- Notebook：`pip install jupyterlab`
- Streamlit Demo：`pip install streamlit streamlit_drawable_canvas`

## 模型下载与放置（外置）
桌面程序默认从“可执行文件或运行目录”的 `models/` 读取权重；也可以设置环境变量自定义路径：
```bash
export UNIMERNET_MODELS_DIR=/path/to/models
```

目录结构要求：
```
models/
  unimernet_base/
    unimernet_base.pth
    tokenizer.json
    config.json
    ...
  unimernet_small/   # 可选
  unimernet_tiny/    # 可选
```

### 一键下载命令（可直接复制）
```bash
# 进入/创建 models 目录
mkdir -p models
cd models

# 使用 Git LFS 下载大文件
git lfs install

# Hugging Face
git clone https://huggingface.co/wanderkid/unimernet_base   # 1.3GB
git clone https://huggingface.co/wanderkid/unimernet_small  # 773MB
git clone https://huggingface.co/wanderkid/unimernet_tiny   # 441MB

# 或 ModelScope
git clone https://www.modelscope.cn/wanderkid/unimernet_base.git
git clone https://www.modelscope.cn/wanderkid/unimernet_small.git
git clone https://www.modelscope.cn/wanderkid/unimernet_tiny.git
```

项目主页与说明：
- https://github.com/opendatalab/UniMERNet

## 启动桌面程序
在项目根目录执行：
```bash
conda activate unimernet
python unimernet_desktop.py
```
特性：
- 启动后按 base → small → tiny 顺序自动加载模型
- 上传/截图/粘贴新图片后自动识别
- 状态栏显示模型加载与渲染方式

## 可选：离线 LaTeX 渲染（本地 MathJax）
- 将 MathJax v3 的 `es5/` 放在可执行文件或项目根目录下（`es5/tex-chtml.js`）
- 找不到本地 `es5` 时将自动回退到在线 CDN

## 常见问题
- 缺少 torchvision：`pip install "torchvision>=0.17.2"`
- 截图只有桌面：为宿主程序开启“屏幕录制”权限（系统设置 → 隐私与安全性 → 屏幕录制）
- 模型未找到：检查 `models/` 目录结构和文件名，或设置 `UNIMERNET_MODELS_DIR`
