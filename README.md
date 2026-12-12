# gpt-image-cli

Generate or edit one image with OpenAI GPT Image. The command saves the original PNG and prints its absolute path, or prints `NO_IMAGE`.

## Install

With Python 3.10 or newer, run `python -m pip install .` from this repository (`py -m pip install .` also works on Windows). Set `OPENAI_API_KEY` in the environment where the command runs.

## Use

Write your prompt in a UTF-8 text file:

```sh
gpt-image prompt.txt
gpt-image edit.txt "original photo.png" reference.png
```

Without input images, the command generates a new image. With input images, it sends them to the edit endpoint in the given order. Use `-` instead of the prompt file to read from stdin. Images are saved to the current directory by default. Pass `--name cover` to save as `cover.png`; if it exists, the command uses `cover-2.png` instead. If the requested name becomes unusable during generation, the command tries a random name in the same directory. See [Options](skills/gpt-image/OPTIONS.md) or run `gpt-image --help`.

The command exits with `0` when it saves an image and `1` when it prints `NO_IMAGE`. It does not retry automatically. `NO_IMAGE` describes the local result; it does not tell you whether the request was billed.

If the API explicitly reports exhausted credits, a usage quota, or a hard spend limit, the command also prints `QUOTA_EXHAUSTED` to stderr. Stdout and the exit code are unchanged. Temporary rate limits do not emit this marker.

## Use with an agent

Copy [`skills/gpt-image/`](skills/gpt-image/) into the agent’s skills directory and make `gpt-image` available on its PATH. You can also run the same command without a skill, or invoke `python gpt_image_cli.py` directly.
