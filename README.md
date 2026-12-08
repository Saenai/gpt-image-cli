# gpt-image-cli

把提示词交给 OpenAI 的 GPT Image 模型。拿到图时，`gpt-image` 保存原图并打印本地路径；没拿到图就打印 `NO_IMAGE`。

## 安装

需要 Python 3.10 或更新版本。从仓库根目录运行 `python -m pip install .`（Windows 也可用 `py -m pip install .`）。安装会带上官方 `openai` Python 包，并在当前 Python 环境中提供 `gpt-image` 命令。运行时从环境变量 `OPENAI_API_KEY` 读取密钥，无需写入提示词或 skill。

## 用法

把提示词存为 UTF‑8 文本文件，然后从希望保存图片的目录运行：

```sh
gpt-image prompt.txt
gpt-image edit.txt "original photo.png" reference.png
```

不传参考图就生成新图；传入图片则按提示词编辑或参考这些图。提示词也能从标准输入读取，把文件名换成 `-` 即可。

每次请求一张图，默认存到当前工作目录。用 `--output-dir DIR` 改目录。模型、尺寸和画质都可省略；需要指定时，见[参数速查与多图参考示例](skills/gpt-image/OPTIONS.md)。也可以通过 Python 直接运行仓库中的 `gpt_image_cli.py`，参数相同。

**返回值只有两种：** 成功时输出图片的绝对路径，退出码为 `0`；没有图片可用时输出 `NO_IMAGE`，退出码为 `1`。工具不会自动重发。连接中断也可能返回 `NO_IMAGE`，它只描述本地结果，不能用来判断服务端是否计费。

## 给 agent 使用

把 [`skills/gpt-image/`](skills/gpt-image/) 整个目录放进 agent 已有的 skills 目录，让 `gpt-image` 在它的 PATH 中可用即可。没有 skill 加载功能的环境也能直接运行同一条命令。
