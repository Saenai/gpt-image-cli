---
name: gpt-image
description: Generate an image from a prompt, optionally using local images as references or editing an existing image.
---

Save the prompt as a UTF-8 text file. Run `gpt-image "prompt.txt"`, appending each reference image path as a separate argument if needed.

Choose `--model`, `--size`, or `--quality` when they serve the image; otherwise use the defaults. See [Options](OPTIONS.md) for values and examples.

Open the returned path to see the image. `NO_IMAGE` means there is no image to use from this run.
