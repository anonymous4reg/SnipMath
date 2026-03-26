# SnipMath · 基于UniMERNet 的公式识别桌面程序

## 1. 程序简介
- 基于 UniMERNet 的本地桌面应用，将图片中的数学表达式识别为 LaTeX。
- 支持图片导入、截图/粘贴等输入方式，识别后可复制 LaTeX，便于论文写作与排版。
- 默认按 base → small → tiny 的顺序加载模型，兼顾识别精度与速度。
- 可选离线渲染：在本地提供 MathJax `es5/tex-chtml.js` 时优先使用本地渲染，否则回退在线渲染。

![image-20260326172025651](D:\pj\py\SnipMath\README.assets\image-20260326172025651.png)

## 2. 开发环境配置（Conda）

前置准备
- 已安装 Anaconda/Miniconda
- 已安装 Git LFS（用于下载大文件），并执行 `git lfs install`
- macOS 建议安装 Xcode Command Line Tools：`xcode-select --install`

一键安装（适用于 macOS，CPU/MPS，可参考用于 Linux/Windows CPU）

```bash
# ==== 创建并进入环境 ====
conda create -n unimernet python=3.10 -y
conda activate unimernet

# ==== 安装 PyTorch（macOS，CPU/MPS）====
python -m pip install --upgrade pip
pip install "torch>=2.2.2" "torchvision>=0.17.2"

# ==== 安装 unimernet开发环境 ====
pip install -U "unimernet[full]"

# ==== 安装项目依赖（核心 + GUI）====
pip install omegaconf==2.3.0 matplotlib iopath timm==0.9.16 \
    opencv-python albumentations==1.4.4 fairscale ftfy==6.2.0 \
    transformers==4.42.4 wand webdataset rapidfuzz termcolor \
    pandas evaluate rich tabulate nltk \
    pypdfium2 pdf2image \
    PyQt6 PyQt6-WebEngine pillow pyperclip pyinstaller
```

说明
- 若使用 Linux/NVIDIA GPU，请前往 PyTorch 官网选择与本机 CUDA 匹配的安装命令。
- 若下载速度较慢，可切换为合适的镜像源。

## 3. 模型权重下载

由于Unimernet模型文件较大，本项目未提供，需要用户自行下载后放入指定位置。下载后，将models文件夹放入工程根目录下，如下所示。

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

从官方渠道下载权重（基于 UniMERNet 官方说明）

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

## 4. 程序打包

本工程采用pyinstaller打包，配置文件UniMERNetDesktop.spec，打包命令

方说明）

```bash
# pyinstaller 打包命令
pyinstaller UniMERNetDesktop.spec --noconfirm
```

参考

- UniMERNet 官方仓库：https://github.com/opendatalab/UniMERNet
