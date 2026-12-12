"""Generate or edit one image. Save the final PNG without streaming previews and print its path."""

import argparse
import base64
import ntpath
import os
import sys
from binascii import crc32
from contextlib import ExitStack, redirect_stderr
from itertools import count
from pathlib import Path, PureWindowsPath
from tempfile import NamedTemporaryFile


QUOTA_CODES = (
    "insufficient_quota", "billing_hard_limit_reached",
    "credit_balance_exhausted", "organization_usage_limit_exceeded",
    "organization_spend_limit_exceeded", "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
)


class QuotaExhausted(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)  # An invalid invocation also returns NO_IMAGE.


def windows_reserved(name):
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(name)
    return PureWindowsPath(name).is_reserved()


def png_stem(name):
    stem = name[:-4] if name.lower().endswith(".png") else name
    if (not stem or stem.strip(" .") != stem
            or any(ord(c) < 32 or c in '<>:"/\\|?*' for c in stem)
            or windows_reserved(stem + ".png")):
        raise ValueError("Expected a filename without a directory")
    return stem


def open_output(directory, stem):
    if stem is None:
        file = NamedTemporaryFile(dir=directory, prefix="gpt-image-", suffix=".png", delete=False)
        return file, Path(file.name)
    for i in count(1):
        path = directory / (f"{stem}.png" if i == 1 else f"{stem}-{i}.png")
        try:
            return path.open("xb"), path
        except FileExistsError:
            continue


def check_output(directory, stem):
    # Open the actual target candidate before paying for a request. Leave no PNG while it runs.
    file, path = open_output(directory, stem)
    try:
        file.close()
    finally:
        path.unlink(missing_ok=True)


def save_image(directory, stem, image):
    try:
        file, path = open_output(directory, stem)
    except OSError:
        if stem is None:
            raise
        # If the requested name became unusable during generation, try one random name.
        file, path = open_output(directory, None)
    try:
        with file as output:
            output.write(image)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path


def intact_png(image):
    """Check PNG chunk framing and checksums without decoding pixels."""
    if not image.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"):
        return False
    data = memoryview(image)
    offset = 8
    has_idat = False
    while offset + 12 <= len(data):
        length = int.from_bytes(data[offset:offset + 4], "big")
        end = offset + length + 12  # Length, type, payload and checksum.
        if end > len(data):
            return False
        if crc32(data[offset + 4:end - 4]) != int.from_bytes(data[end - 4:end], "big"):
            return False
        kind = data[offset + 4:offset + 8]
        if kind == b"IEND":
            return length == 0 and end == len(data) and has_idat
        if kind == b"IDAT" and length:
            has_idat = True
        offset = end
    return False


def generate(argv):
    parser = Parser(prog="gpt-image", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("prompt_file", metavar="PROMPT_FILE|-", help="UTF-8 prompt file, or - for stdin")
    parser.add_argument("references", metavar="REFERENCE", type=Path, nargs="*",
                        help="Local reference images for editing, in input order.\nOmit to generate from text.")
    parser.add_argument("--model", metavar="ID", default="gpt-image-2.6-sunburst",
                        help="Any supported Image API model ID.\nDefault: %(default)s (detail).\nFor speed: gpt-image-2.6-flare.")
    parser.add_argument("--size", help="auto (default) or WIDTHxHEIGHT, e.g. 1024x1024,\n1536x1024, or 1024x1536.")
    parser.add_argument("--quality", help="GPT Image 2.6: auto (default), low, medium, high, xhigh, max.")
    parser.add_argument("--complexity", help="Planning effort: low, medium, or high (default on GPT Image 2.6).")
    parser.add_argument("--background", help="GPT Image 2.6: auto (default), opaque, or transparent.")
    parser.add_argument("--moderation", help="auto (standard filtering, default) or low (less restrictive).")
    parser.add_argument("--output-dir", type=Path, default=Path.cwd(),
                        help="Where to save the PNG (default: current directory).\nCreated if missing.")
    parser.add_argument("--name", metavar="FILENAME",
                        help="Output filename, with or without .png.\nAdds a number if the name is taken.")
    args = parser.parse_intermixed_args(argv)
    stem = png_stem(args.name) if args.name is not None else None

    source = sys.stdin.buffer.read() if args.prompt_file == "-" else Path(args.prompt_file).read_bytes()
    prompt = source.decode("utf-8-sig")
    if not prompt.strip():
        raise ValueError("Empty prompt")
    dest = args.output_dir.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    check_output(dest, stem)

    from openai import APIStatusError, OpenAI

    options = {k: v for k, v in (("size", args.size), ("quality", args.quality)) if v is not None}
    # Forward optional API fields even when using an older SDK.
    extra = {key: getattr(args, key) for key in ("complexity", "background", "moderation")
             if getattr(args, key) is not None}
    if extra:
        options["extra_body"] = extra
    with ExitStack() as stack:
        refs = [stack.enter_context(path.open("rb")) for path in args.references]
        client = stack.enter_context(OpenAI(max_retries=0))
        try:
            if refs:
                result = client.images.edit(image=refs, model=args.model, prompt=prompt, **options)
            else:
                result = client.images.generate(model=args.model, prompt=prompt, **options)
        except APIStatusError as error:
            # A specific code takes precedence over the broader error type.
            if error.code in QUOTA_CODES or (error.code is None and error.type == "insufficient_quota"):
                raise QuotaExhausted from None
            raise

    image = base64.b64decode(result.data[0].b64_json, validate=True)
    if not intact_png(image):
        raise ValueError("No PNG image")
    return save_image(dest, stem, image)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Also when a Windows caller captures stdout.
    try:
        with open(os.devnull, "w") as quiet, redirect_stderr(quiet):
            path = generate(argv)
    except (Exception, KeyboardInterrupt) as error:
        if isinstance(error, QuotaExhausted):
            print("QUOTA_EXHAUSTED", file=sys.stderr)
        print("NO_IMAGE")
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
