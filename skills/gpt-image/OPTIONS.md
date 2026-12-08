# GPT Image 参数速查

直接运行 `gpt-image prompt.txt` 即可。模型默认是 `gpt-image-2.6-sunburst`，尺寸和画质交给 API 自动选择。下面的选项对生成和编辑都适用。

| 选项 | 可用值与选择依据 |
| --- | --- |
| `--model ID` | [`gpt-image-2.6-sunburst`](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst) 偏重细节；[`gpt-image-2.6-flare`](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare) 适合快速迭代。上一代的 ID 是 `gpt-image-2.5-sunburst`、`gpt-image-2.5-flare`。也可传其他 GPT Image 模型 ID，能否使用取决于 API 项目权限。 |
| `--size 宽x高` | 推荐尺寸：`1024x1024`（方形）、`1536x1024`（横向）、`1024x1536`（纵向）。`auto` 或省略：根据提示词选。尺寸以像素为单位，用小写字母 `x` 连接。 |
| `--quality 档位` | 2.6 和 2.5 的 Sunburst、Flare 都支持 `low`、`medium`、`high`、`xhigh`、`max`，也可传 `auto` 或省略。`low` 适合快速草稿；更高档位更偏重细节，通常更慢、成本更高。较早的 `gpt-image-2` 最高到 `high`。 |
| `--output-dir 目录` | 图片保存位置，默认是运行命令时的目录。 |

**自定义尺寸：** 2.6 和 2.5 的 Sunburst、Flare 还接受 `1536x864`（16:9）这类尺寸。宽和高都必须是 16 的倍数，长边不超过 3840 像素，长短边之比不超过 3:1，总像素数在 655,360 至 8,294,400 之间。对于 2.5，官方将高于 `2560x1440` 的分辨率标为实验性。[OpenAI 尺寸和画质指南](https://developers.openai.com/api/docs/guides/image-generation#size-and-quality-options)（核对日期：2026-12-08）。

**示例：** 快速生成一张方形草稿：

```sh
gpt-image prompt.txt --model gpt-image-2.6-flare --size 1024x1024 --quality low
```

按两张参考图编辑：先在 `edit.txt` 写「保留第一张图的杯形，把第二张图的釉色用在杯身上」，再运行：

```sh
gpt-image edit.txt "cup photo.png" glaze.png --size 1024x1536 --quality high
```

不传图片时按提示词[生成](https://developers.openai.com/api/reference/resources/images/methods/generate)；传入图片时按给定顺序用于[编辑](https://developers.openai.com/api/reference/resources/images/methods/edit)。即使传入多张参考图，一次调用也只请求一张结果图，返回值仍是图片的本地路径或 `NO_IMAGE`。
