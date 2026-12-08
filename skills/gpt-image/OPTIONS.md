# Image options

All flags are optional and work for generation and edits.

| Flag | Values |
| --- | --- |
| `--model ID` | `gpt-image-2.6-sunburst` (default), `gpt-image-2.6-flare` (faster), or another GPT Image model your project can access. |
| `--size WxH` | `auto` (default), `1024x1024` (square), `1536x1024` (landscape), `1024x1536` (portrait). Custom sizes depend on the model. |
| `--quality LEVEL` | `auto` (default), `low`, `medium`, `high`; supported models also offer `xhigh` and `max`. |
| `--complexity LEVEL` | Planning effort: `low`, `medium`, `high`. Omit for the model default. |
| `--background MODE` | `auto` (default), `opaque`, `transparent`. Support varies by model. |
| `--moderation MODE` | `auto` (default) or `low`. Content moderation still applies. |
| `--name FILENAME` | Optional output name, with or without `.png`. Defaults to a random name. Collisions add `-2`, `-3`, and so on. |
| `--output-dir DIR` | Defaults to the current directory. |

```sh
gpt-image edit.txt original.png reference.png --quality high
```

Reference images are passed in order. Each call requests one output image. See [OpenAI’s Image API guide](https://developers.openai.com/api/docs/guides/image-generation#size-and-quality-options) for model-specific limits.
