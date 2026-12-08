"""Generate or edit one GPT Image and print its saved path."""

import argparse
import base64
import os
import sys
from contextlib import ExitStack, redirect_stderr
from pathlib import Path
from tempfile import NamedTemporaryFile


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)  # An invalid invocation also returns NO_IMAGE.


def generate(argv):
    parser = Parser(prog="gpt-image", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("prompt_file", metavar="PROMPT_FILE|-", help="UTF-8 prompt file, or - for stdin")
    parser.add_argument("references", metavar="REFERENCE", type=Path, nargs="*",
                        help="Local reference images for editing, in input order.\nOmit to generate from text.")
    parser.add_argument("--model", metavar="ID", default="gpt-image-2.6-sunburst",
                        help="Any supported Image API model ID.\nDefault: %(default)s (detail).\nFor speed: gpt-image-2.6-flare.")
    parser.add_argument("--size", help="auto or WIDTHxHEIGHT, e.g. 1024x1024, 1536x1024,\nor 1024x1536. Omit for the API default.")
    parser.add_argument("--quality", help="GPT Image 2.6: auto, low, medium, high, xhigh, max.\nOmit for the API default.")
    parser.add_argument("--output-dir", type=Path, default=Path.cwd(),
                        help="Where to save the PNG (default: current directory).\nCreated if missing.")
    args = parser.parse_intermixed_args(argv)

    source = sys.stdin.buffer.read() if args.prompt_file == "-" else Path(args.prompt_file).read_bytes()
    prompt = source.decode("utf-8-sig")
    if not prompt.strip():
        raise ValueError("Empty prompt")
    dest = args.output_dir.resolve()
    dest.mkdir(parents=True, exist_ok=True)

    from openai import OpenAI

    options = {k: v for k, v in (("size", args.size), ("quality", args.quality)) if v is not None}
    with ExitStack() as stack:
        refs = [stack.enter_context(path.open("rb")) for path in args.references]
        client = stack.enter_context(OpenAI(max_retries=0))
        if refs:
            result = client.images.edit(image=refs, model=args.model, prompt=prompt, **options)
        else:
            result = client.images.generate(model=args.model, prompt=prompt, **options)

    image = base64.b64decode(result.data[0].b64_json, validate=True)
    # PNG is the Image API's default. Discard empty, mislabeled, or truncated data.
    if not (image.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
            and image.endswith(b"\0\0\0\0IEND\xaeB`\x82")):
        raise ValueError("No PNG image")
    # Exclusive creation: simultaneous runs cannot overwrite one another.
    file = NamedTemporaryFile(dir=dest, prefix="gpt-image-", suffix=".png", delete=False)
    path = Path(file.name)
    try:
        with file:
            file.write(image)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Also when a Windows caller captures stdout.
    try:
        with open(os.devnull, "w") as quiet, redirect_stderr(quiet):
            path = generate(argv)
    except (Exception, KeyboardInterrupt):
        print("NO_IMAGE")
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
