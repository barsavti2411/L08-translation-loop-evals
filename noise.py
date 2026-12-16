"""Seeded character-level and word-level noise injector preserving punctuation."""

from __future__ import annotations

import argparse
import pathlib
import random
import re
import sys

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+|[^A-Za-z0-9\s]+|\s+")

KEYBOARD_NEIGHBORS: dict[str, str] = {
    "1": "2q",
    "2": "13qw",
    "3": "24we",
    "4": "35er",
    "5": "46rt",
    "6": "57ty",
    "7": "68yu",
    "8": "79ui",
    "9": "80io",
    "0": "9op",
    "q": "12wa",
    "w": "23qesa",
    "e": "34wrd s".replace(" ", ""),
    "r": "45etdf",
    "t": "56ryfg",
    "y": "67tugh",
    "u": "78yihj",
    "i": "89uojk",
    "o": "90ipkl",
    "p": "0ol",
    "a": "qwsz",
    "s": "wedxza",
    "d": "erfcxs",
    "f": "rtgvcd",
    "g": "tyhbvf",
    "h": "yujnbg",
    "j": "uikmnh",
    "k": "iolmj",
    "l": "opk",
    "z": "asx",
    "x": "zsdc",
    "c": "xdfv",
    "v": "cfgb",
    "b": "vghn",
    "n": "bhjm",
    "m": "njk",
}

UNRELATED_WORDS: tuple[str, ...] = (
    "umbrella",
    "bicycle",
    "teapot",
    "glacier",
    "saxophone",
    "lantern",
    "pineapple",
    "volcano",
    "compass",
    "sandwich",
    "anchor",
    "giraffe",
    "cactus",
    "telescope",
    "accordion",
    "marble",
    "feather",
    "submarine",
    "turnip",
    "suitcase",
    "violin",
    "penguin",
    "toaster",
    "carpet",
    "hammer",
    "whale",
    "pretzel",
    "envelope",
    "ladder",
    "mushroom",
    "backpack",
    "lighthouse",
    "squirrel",
    "helicopter",
    "trombone",
    "avocado",
    "windmill",
    "wrench",
    "canoe",
    "hedgehog",
    "pancake",
    "snowflake",
    "skateboard",
    "boomerang",
)


def parse_level(raw: str | float) -> float:
    """Parse noise level from either [0, 1] fraction or [0, 100]% percentage."""
    text = str(raw).strip()
    is_pct = text.endswith("%")
    value = float(text[:-1] if is_pct else text)
    if is_pct or value > 1.0:
        value /= 100.0
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"Noise level must be in [0, 1] or [0%, 100%], got {raw!r}")
    return value


def _keyboard_replace(ch: str, rng: random.Random) -> str:
    neighbors = KEYBOARD_NEIGHBORS.get(ch.lower())
    if not neighbors:
        return ch
    replacement = rng.choice(neighbors)
    return replacement.upper() if ch.isupper() else replacement


def _apply_char_noise_to_token(
    token: str,
    level: float,
    rng: random.Random,
    ops: tuple[str, ...],
) -> str:
    chars = list(token)
    out: list[str] = []
    i = 0
    while i < len(chars):
        if rng.random() >= level:
            out.append(chars[i])
            i += 1
            continue

        op = rng.choice(ops)
        if op == "swap" and i + 1 < len(chars):
            out.append(chars[i + 1])
            out.append(chars[i])
            i += 2
        elif op == "delete" and (len(out) + (len(chars) - i - 1)) >= 1:
            # Keep at least one character so words are not deleted entirely.
            i += 1
        else:
            out.append(_keyboard_replace(chars[i], rng))
            i += 1
    return "".join(out)


def _match_case(word: str, template: str) -> str:
    if template.isupper() and len(template) > 1:
        return word.upper()
    if template[:1].isupper():
        return word.capitalize()
    return word


def apply_noise(text: str, noise_type: str, level: float, seed: int | None = None) -> str:
    """Apply seeded character or word noise while preserving punctuation and whitespace."""
    rng = random.Random(seed)
    tokens = TOKEN_PATTERN.findall(text)

    if noise_type == "word":
        out_tokens: list[str] = []
        for token in tokens:
            if token.isalnum() and rng.random() < level:
                choices = [w for w in UNRELATED_WORDS if w != token.lower()]
                replacement = _match_case(rng.choice(choices), token)
                out_tokens.append(replacement)
            else:
                out_tokens.append(token)
        return "".join(out_tokens)

    op_map: dict[str, tuple[str, ...]] = {
        "char": ("replace", "delete", "swap"),
        "replace": ("replace",),
        "delete": ("delete",),
        "swap": ("swap",),
    }
    if noise_type not in op_map:
        raise ValueError(f"Unsupported noise type: {noise_type!r}")

    ops = op_map[noise_type]
    return "".join(
        _apply_char_noise_to_token(token, level, rng, ops) if token.isalnum() else token
        for token in tokens
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Inject seeded character or word noise.")
    parser.add_argument("input", nargs="?", help="Input UTF-8 text file path (or '-' for stdin).")
    parser.add_argument("--text", help="Inline input text instead of a file path.")
    parser.add_argument(
        "--type",
        required=True,
        choices=["char", "word", "replace", "delete", "swap"],
        help="Noise type.",
    )
    parser.add_argument(
        "--level",
        required=True,
        help="Noise probability in [0, 1] or percentage (e.g. 0.2, 20, 20%%).",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility.")
    parser.add_argument("--output", help="Optional UTF-8 output file path.")
    args = parser.parse_args()

    if args.text is not None:
        source_text = args.text
    elif args.input and args.input != "-":
        source_text = pathlib.Path(args.input).read_text(encoding="utf-8")
    else:
        source_text = sys.stdin.read()

    level = parse_level(args.level)
    noisy = apply_noise(source_text, args.type, level, args.seed)

    if args.output:
        pathlib.Path(args.output).write_text(noisy, encoding="utf-8")
    else:
        sys.stdout.write(noisy)


if __name__ == "__main__":
    main()
