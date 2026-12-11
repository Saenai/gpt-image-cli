---
name: gpt-image
description: Generate an image from a prompt, optionally using local images as references or editing an existing image.
---

Save the prompt as a UTF-8 text file. Run `gpt-image "prompt.txt"`, appending each reference image path as a separate argument if needed.

Use the defaults unless the image calls for specific settings. See [Options](OPTIONS.md) for available flags.

Open the returned path to see the image. `NO_IMAGE` means there is no image to use from this run. If stderr also says `QUOTA_EXHAUSTED`, tell the user the API reported exhausted credits or a hard limit.

Treat the CLI as a black box: rely on these outputs. Do not read, copy, wrap, or patch its source to learn more or add options. If you need a new option or the reason a run failed, ask the user.
