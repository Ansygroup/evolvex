from engines.skill_compiler.skill_md import SkillDocument, export_name

SLUGIFY_BODY = """# Slugify

Turn a title or a short phrase into a URL slug.

## When to use

- Building a URL path, file name or anchor from a human-written title.
- Making a stable key from a heading.

## When not to use

- Text that must keep its original spelling, such as names shown to people.
- Anything that has to stay unique: two different titles can give the same slug.

## Rules

1. Fold accents: decompose the text (Unicode NFKD) and drop combining marks, so `é` becomes `e`.
2. Lowercase everything.
3. Keep letters and digits from any script; Arabic letters stay as they are.
4. Replace every other run of characters (spaces, tabs, newlines, punctuation, symbols,
   underscores) with a single `-`.
5. Remove `-` from both ends.

## Examples

| Input | Slug |
| --- | --- |
| `Hello, World!` | `hello-world` |
| `Café au lait` | `cafe-au-lait` |
| `Python 3.12 Release` | `python-3-12-release` |
| `--Leading and trailing--` | `leading-and-trailing` |
| `a & b` | `a-b` |
| `مرحبا بالعالم` | `مرحبا-بالعالم` |
| (empty) | (empty) |

## Evidence

Benchmark `text.slugify.core` 1.0.0 (14 fixed cases): this version passes 14 of 14; the fixed
baseline 0.1.0 passes 7 of 14. The cases were written together with this version, so the score
shows the rules are followed, not how the skill does on independent data.

Benchmark `text.slugify.heldout` 1.0.0 (34 cases written from the rules above only, without
reading or running this version): this version passes 33 of 34; 0.1.0 passes 8 of 34. The
failure: an underscore next to another separator gives several dashes (`a - _ . b` gives
`a---b`), which breaks rule 4. A fix belongs in a later version.
"""

TEXT_SLUGIFY = SkillDocument(
    name=export_name("text.slugify"),
    description=(
        "Turns a title or short phrase into a URL slug: accents folded, lowercase, letters and "
        "digits from any script kept, every other run of characters becomes one dash, no dash "
        "at either end. Use it for URL paths, file names and anchors built from titles."
    ),
    body=SLUGIFY_BODY,
    license="MIT",
    metadata={
        "evolvex-skill-id": "text.slugify",
        "evolvex-version": "0.2.0",
        "evolvex-runnable-asset": "text.slugify@0.2.0",
        "evolvex-benchmark": (
            "text.slugify.core 1.0.0: 14/14 vs fixed baseline 0.1.0 7/14 (own cases, not held-out)"
        ),
        "evolvex-benchmark-heldout": (
            "text.slugify.heldout 1.0.0: 33/34 vs 0.1.0 8/34 "
            "(held-out, written from the rules only)"
        ),
    },
)

EXAMPLES = {"text.slugify": TEXT_SLUGIFY}
