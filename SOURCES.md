# Dataset sources and licenses

No user documents are used. Every clean target comes from one of these:

| Source | License | Pinned commit | Files used |
| --- | --- | --- | --- |
| Synthetic documents from `synth.py` (seeded word banks, example.com URLs) | Generated here, no third-party text | n/a | 1,500 docs (seeds 1000-2499) |
| [prettier/prettier](https://github.com/prettier/prettier) docs | MIT | ecd7fc5529548a6f9df4f82dce9c023d8b696fd0 | `docs/*.md` |
| [DavidAnson/markdownlint](https://github.com/DavidAnson/markdownlint) docs | MIT | 92992da11c2da77f8c4261378563098f3dc77f80 | `doc/*.md`, `README.md` |
| [markdown-it/markdown-it](https://github.com/markdown-it/markdown-it) docs | MIT | a8c00d474ec9b304fad9b71c16d6fa8b4909279e | `docs/*.md`, `README.md` |

Public docs are split at `##` headings into 250-3,000 character chunks. Chunks with front matter, JSX/MDX, inline HTML,
admonitions, or markdownlint directives are skipped. Each clean target is Prettier -> markdownlint --fix -> Prettier
and kept only if it has 0 markdownlint errors and is stable. Inputs are made by `corrupt.py` (27 content-preserving
corruptions, 3-7 per example) and checked so the word sequence is unchanged.

Split is by source group (file or synthetic doc), so chunks from the same file never cross splits.

## Easy-reading experiment sources

The easy-reading experiment in `easyread/` uses synthetic documents from `easyread/gen.py` plus MIT-licensed documentation chunks from prettier/prettier (ecd7fc5) and markdown-it/markdown-it (a8c00d4), with fenced code blocks removed. See `README.md` and `THIRD_PARTY_NOTICES.md`.
