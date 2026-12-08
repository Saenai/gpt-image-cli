# Image options

All flags are optional. The settings below apply to generation and edits with GPT Image 2.6.

| Flag | Values |
| --- | --- |
| `--model ID` | `gpt-image-2.6-sunburst` (CLI default), `gpt-image-2.6-flare` (faster), or another GPT Image model your project can access. |
| `--size WxH` | `auto` (default), `1024x1024` (square), `1536x1024` (landscape), `1024x1536` (portrait). Custom sizes depend on the model. |
| `--quality LEVEL` | `auto` (default), `low`, `medium`, `high`, `xhigh`, `max`. |
| `--complexity LEVEL` | Planning effort: `low`, `medium`, `high` (default for both Sunburst and Flare). |
| `--background MODE` | `auto` (default), `opaque`, `transparent`. |
| `--moderation MODE` | `auto` (standard filtering, default) or `low` (less restrictive). |
| `--name FILENAME` | Optional output name, with or without `.png`. Defaults to a random name. Collisions add `-2`, `-3`, and so on. |
| `--output-dir DIR` | Defaults to the current directory. |

```sh
gpt-image edit.txt original.png reference.png --quality high
```

Reference images are passed in order. A successful call saves one final PNG. There are no streamed previews.

OpenAI: [GPT Image 2.6 settings](https://developers.openai.com/api/docs/guides/image-prompting?model=gpt-image-2.6) · [Content moderation](https://developers.openai.com/api/docs/guides/image-generation#content-moderation).
