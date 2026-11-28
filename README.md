# Easy-reading Markdown restyle with Inkling 2 Mini on Tinker

**Status:** Complete. Two supervised fine-tunes (v1 and v2) on the Tinker free tier, evaluated on held-out documents. All numbers below come from the eval files in `easyread/results/`.

This is a Featured Project write-up for a small supervised fine-tune on Tinker. We trained Inkling 2 Mini, using LoRA on the official free tier (`thinkingmachines/Inkling-2-Mini:peft:65536:free`), to turn a wall of Markdown into easier reading. The model must keep every original word, in order. It may only change layout and markup: headings, short paragraphs, lists, light bold, and a TL;DR built from sentences already in the source.

EazyReader is a free Markdown reader for Mac and PC. It runs locally and does not need an account. Messy, unstructured Markdown is hard to scan in a reader. A syntax linter can tidy punctuation. It cannot decide how to restyle a document for easy reading. That is the gap this experiment tests.

The first checkpoint (v1) was measured on 55 held-out documents against the prompted base model and a rule-based restyler. It kept the words but rarely used lists. A second checkpoint (v2) fixed that by giving the input a light list cue and adding more list examples. Both are compared below, with a model-judged side-by-side comparison.

## Task

Input is a flattened wall of text. Heading marks, list marks, and paragraph breaks have been removed, but every word is still there, in order. In v1 the input had no trace of lists. In v2 the input keeps one cue: bullet items are joined with `; ` and each starts with a capital letter, and numbered items appear as `(1) ... (2) ...`. The cue punctuation is the only extra signal.

The target is easy-reading Markdown that:

- Restores a heading hierarchy (`#`, `##`, `###`).
- Breaks long runs into paragraphs of at most three sentences.
- Turns runs of parallel short items into bullet lists.
- Bolds the main key term once per section, at its first occurrence.
- Adds one block quote after the first heading, `> **TL;DR:**`, followed by the first sentence of the first paragraph under each of the first three headings, copied word for word from the source.

The hard rule is content preservation. The model may not add, remove, reword, or reorder any word or fact. The TL;DR is allowed to reuse source sentences. Those reused words are excluded from the body-level word-match check.

## Data

No user documents were used. EazyReader runs locally, and nothing from anyone's library, app data, or MCP session went into the dataset.

The dataset has two sources:

- Synthetic documents generated here by `easyread/gen.py`, from seeded word banks and example.com-style URLs, with no third-party text.
- MIT-licensed public documentation, with code fences removed, from [prettier/prettier](https://github.com/prettier/prettier) at commit `ecd7fc5529548a6f9df4f82dce9c023d8b696fd0` and [markdown-it/markdown-it](https://github.com/markdown-it/markdown-it) at commit `a8c00d474ec9b304fad9b71c16d6fa8b4909279e`. Public files were split at heading boundaries and filtered for length and format. Chunks with front matter, JSX or MDX, inline HTML, admonitions, or linter directives were skipped.

Targets were produced by a deterministic restyler (`easyread/rules.py`). Inputs were produced by flattening that same source, dropping structure but keeping every word. A pair was kept only if the target's non-TL;DR words exactly matched the input words, in order.

The split is by source group (one synthetic document, or one public file). Chunks from the same file never cross splits. After filtering and deduplication, the kept set is 569 train, 45 validation, and 55 held-out test documents. The test set is 50 synthetic documents and 5 Prettier documentation chunks. The training and validation sets also include two markdown-it chunks in train, and further Prettier chunks in train and validation.

## Training

We ran LoRA supervised fine-tuning on Tinker, on the free-tier Inkling 2 Mini model only. The training client is created with LoRA rank 32. The optimizer is AdamW, with learning rate `3e-4` and linear decay. Batch size is 16. We trained for 2 epochs, 72 steps. Loss is cross-entropy on the assistant reply, with reasoning effort set to 0.0. The same system prompt used at evaluation is used during training. A free-tier guard refuses any other model ID.

Validation loss per token fell from 0.155 at the first step to 0.034 at the last logged step.

The v1 sampler checkpoint was first saved with a 7-day TTL. We later removed the expiry, so it stays on Tinker until deleted. The v2 run is described in the v2 section below.

## Evaluation

All v1 figures below are from the same 55 held-out test documents. Three systems were compared, plus gold targets as a reference for structure:

- **Fine-tune (v1).** The LoRA checkpoint, sampled at temperature 0.0, with the easy-reading system prompt.
- **Base.** The same Inkling 2 Mini base model, same prompt, same sampling settings, no trained LoRA weights.
- **Rules.** A deterministic restyler that cannot recover headings or lists from a flattened wall of text. It splits the wall into three-sentence paragraphs, bolds the most repeated eligible word once, and writes a TL;DR from the first two sentences.

Metrics are automatic:

- Word-level preservation of the body (TL;DR line removed) against the input wall: share of documents where every word is kept, plus the share of words dropped, changed, or added.
- Whether a TL;DR is present, and whether its sentences are verbatim spans of the source.
- Structure counts: headings, paragraph length, bold terms, and list items, compared with the gold-target averages.
- Flesch reading ease. When the words do not change, this score should stay with the source.

A pairwise preference test, judged by the base model with randomized left/right order, is reported below. It is model-judged, not human-judged.

### v1 results on 55 held-out documents

| Metric | Fine-tune (v1) | Base | Rules | Target (gold) |
| --- | --- | --- | --- | --- |
| Documents with every original word kept | 96.4% | 9.1% | 100% | 100% (by construction) |
| Words dropped | 0.04% | 3.9% | 0% | 0% |
| Words changed | 0% | 8.2% | 0% | 0% |
| TL;DR present | 100% | 76% | 100% | 100% |
| TL;DR uses source wording | 100% | 62% of the TL;DRs that were present | 100% | 100% |
| Headings per document | 3.67 | 4.33 | 0 | 3.67 |
| Average paragraph length (words) | 26.6 (longest 37) | 39.2 (longest 291) | 31.0 | 24.6 |
| Bold terms per document | 3.1 | 8.5 | 1 | 3.6 |
| List items per document | 1.3 |  |  | 7.3 |

Unformatted input averaged 340.6 words per paragraph. Blank cells are metrics not included in this v1 summary, not zeroes. Flesch reading ease is reported in the prose below, not in the table. These v1 numbers use the original input format with no list cue.

The main v1 finding is about faithfulness and layout, not a claim that the model already beats every baseline on every metric. The fine-tune kept every original word on 96.4% of documents and never changed or added words in this eval. The prompted base model did so on only 9.1% of documents. It dropped 3.9% of words, changed 8.2%, and often ran on and repeated text. The fine-tune added a TL;DR to every document, each one using the source's own wording, and its heading and paragraph-length averages sat close to the targets. The rule-based restyler still leads on exact word keeping, at 100%. It cannot restore headings, which stay at 0 per document. Lists are the fine-tune's weakest area: 1.3 list items per document, against a target of 7.3. We checked whether this was a counting artifact. It was not: all 72 list markers in the v1 outputs are `-` bullets, and the counter sees every one. The cause is the input. A list item and an ordinary sentence look identical once the markers are stripped, so v1 had nothing to go on.

Flesch reading ease was 62.4 for the fine-tune, unchanged from the source, as expected when the words themselves do not change.

## Raw outputs

The example below is a held-out Prettier documentation chunk (MIT license), not a synthetic document. Input is the flattened wall. Gold is the deterministic target. Fine-tune and base are real model outputs from the v1 eval. The rule-based output is included for comparison.

**Input (wall of text):**

> File patterns Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path. If the path points to an existing file, Prettier CLI proceeds with that file and doesn’t resolve the path as a glob pattern. If the path points to an existing directory, Prettier CLI recursively finds supported files in that directory. This resolution process is based on file extensions and well-known file names that Prettier and its [plugins](plugins.md) associate with supported languages. Otherwise, the entry is resolved as a glob pattern using the [glob syntax from the `fast-glob` module](https://github.com/mrmlnc/fast-glob#pattern-syntax). Prettier CLI will ignore files located in `node_modules` directory. To opt out from this behavior, use `--with-node-modules` flag. Prettier CLI will not follow symbolic links when expanding arguments. To escape special characters in globs, one of the two escaping syntaxes can be used: `prettier "\[my-dir]/*.js"` or `prettier "[[]my-dir]/*.js"`. Both match all JS files in a directory named `[my-dir]`, however the latter syntax is preferable as the former doesn’t work on Windows, where backslashes are treated as path separators.

**Gold target** (restores a heading, a source-worded TL;DR, short paragraphs, and a three-item list):

```markdown
## File patterns

> **TL;DR:** Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path.

Given a list of paths/patterns, the **Prettier** CLI first treats every entry in it as a literal path.

- If the path points to an existing file, Prettier CLI proceeds with that file and doesn’t resolve the path as a glob pattern.

- If the path points to an existing directory, Prettier CLI recursively finds supported files in that directory. This resolution process is based on file extensions and well-known file names that Prettier and its [plugins](plugins.md) associate with supported languages.

- Otherwise, the entry is resolved as a glob pattern using the [glob syntax from the `fast-glob` module](https://github.com/mrmlnc/fast-glob#pattern-syntax).

Prettier CLI will ignore files located in `node_modules` directory. To opt out from this behavior, use `--with-node-modules` flag.

Prettier CLI will not follow symbolic links when expanding arguments.

To escape special characters in globs, one of the two escaping syntaxes can be used: `prettier "\[my-dir]/*.js"` or `prettier "[[]my-dir]/*.js"`. Both match all JS files in a directory named `[my-dir]`, however the latter syntax is preferable as the former doesn’t work on Windows, where backslashes are treated as path separators.
```

**Fine-tune (v1).** It keeps every original word, adds a heading and a source-worded TL;DR, and shortens paragraphs. It does not turn the three parallel "If / If / Otherwise" sentences into a list, which is the weak spot this example is meant to show.

```markdown
# File patterns

> **TL;DR:** Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path.

Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path. If the path points to an existing file, Prettier CLI proceeds with that file and doesn’t resolve the path as a glob pattern.

If the path points to an existing directory, Prettier CLI recursively finds supported files in that directory. This resolution process is based on file extensions and well-known file names that Prettier and its [plugins](plugins.md) associate with supported languages.

Otherwise, the entry is resolved as a glob pattern using the [glob syntax from the `fast-glob` module](https://github.com/mrmlnc/fast-glob#pattern-syntax). Prettier CLI will ignore files located in `node_modules` directory. To opt out from this behavior, use `--with-node-modules` flag.

Prettier CLI will not follow symbolic links when expanding arguments. To escape special characters in globs, one of the two escaping syntaxes can be used: `prettier "\[my-dir]/*.js"` or `prettier "[[]my-dir]/*.js"`. Both match all JS files in a directory named `[my-dir]`, however the latter syntax is preferable as the former doesn’t work on Windows, where backslashes are treated as path separators.
```

**Base model.** It also adds a heading and a TL;DR, but it rewrites the first body sentence. The source says "Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path." The base model writes "Prettier CLI first treats every entry in a list of paths/patterns as a literal path."

```markdown
# File patterns

> **TL;DR:** Given a list of paths/patterns, the Prettier CLI first treats every entry in it as a literal path.

**Prettier CLI** first treats every entry in a list of paths/patterns as a literal path. If the path points to an existing file, Prettier CLI proceeds with that file and doesn’t resolve the path as a glob pattern. If the path points to an existing directory, Prettier CLI recursively finds supported files in that directory.

This resolution process is based on file extensions and well-known file names that Prettier and its [plugins](plugins.md) associate with supported languages. Otherwise, the entry is resolved as a glob pattern using the [glob syntax from the `fast-glob` module](https://github.com/mrmlnc/fast-glob#pattern-syntax).

Prettier CLI will ignore files located in `node_modules` directory. To opt out from this behavior, use `--with-node-modules` flag. Prettier CLI will not follow symbolic links when expanding arguments.

To escape special characters in globs, one of the two escaping syntaxes can be used: `prettier "\[my-dir]/*.js"` or `prettier "[[]my-dir]/*.js"`. Both match all JS files in a directory named `[my-dir]`, however the latter syntax is preferable as the former doesn’t work on Windows, where backslashes are treated as path separators.
```

**Rules.** Word-for-word preservation is exact, but there is no heading, and the TL;DR starts by echoing the heading phrase "File patterns" as if it were part of the first sentence.

## v2: list cue and more list examples

v2 changes two things. The input carries the list cue described in the Task section, and the training set has more list examples, including numbered lists and prose paragraphs that use `;` between clauses with a lowercase word after it (negative examples, so the model does not turn every semicolon into a list). The system prompt explains the cue. Everything else matches v1: LoRA rank 32, AdamW, learning rate `3e-4` with linear decay, batch 16, 2 epochs, free tier only.

v2 data: 1,089 train documents (the 569 v1 training documents re-flattened with the cue, plus 520 new synthetic documents), 65 validation documents, and two test sets. Test A is the same 55 held-out documents as v1, with the same gold targets, flattened with the cue. Test B is 30 new synthetic documents with numbered lists, never seen in training. Training ran 138 steps. Validation loss per token went from 0.1325 at the first step to 0.0136 at the last logged step.

All systems below were run on the same inputs. Base uses the v2 prompt. v1 uses its own v1 prompt, because that is the prompt it was trained with.

### Test A: the same 55 held-out documents (cue format)

| Metric | v2 | v1 | Base | Rules | Gold |
| --- | --- | --- | --- | --- | --- |
| Documents with every original word kept | 98.2% | 94.5% | 7.3% | 100% | 100% |
| Words dropped | 0.01% | 0.09% | 0.06% | 0% | 0% |
| Words changed | 0% | 0% | 0.05% | 0% | 0% |
| Words added | 0% | 0% | 547% (runaway repetition) | 0% | 0% |
| TL;DR present | 100% | 100% | 36% | 100% | 100% |
| TL;DR sentences verbatim from source | 100% | 86% | 60% | 100% | 100% |
| Headings per document | 3.67 | 3.67 | 1.95 | 0 | 3.67 |
| Average paragraph length (words) | 26.4 (longest 37.9) | 28.8 (longest 47.0) | 44.3 (longest 304.8) | 37.1 (longest 68.8) | 24.6 (longest 36.7) |
| Bold terms per document | 3.45 | 2.96 | 5.6 | 1 | 3.56 |
| List items per document | 7.22 | 0.93 | 26.5 | 0 | 7.25 |

### Test B: 30 new synthetic documents with numbered lists

| Metric | v2 | v1 | Base | Rules | Gold |
| --- | --- | --- | --- | --- | --- |
| Documents with every original word kept | 100% | 83.3% | 0% | 100% | 100% |
| Words dropped | 0% | 0.13% | 0% | 0% | 0% |
| Words added | 0% | 0% | 743% (runaway repetition) | 0% | 0% |
| TL;DR sentences verbatim from source | 100% | 78% | 56% | 100% | 100% |
| Headings per document | 3.83 | 3.83 | 2.7 | 0 | 3.83 |
| Average paragraph length (words) | 28.5 | 33.1 | 40.9 | 48.3 | 27.5 |
| List items per document | 10.7 | 1.5 | 30.1 | 0 | 10.7 |

Reading these tables:

- v2 raised list items from 0.93 to 7.22 per document on Test A, against a gold average of 7.25, and from 1.5 to 10.7 on Test B, matching gold's 10.7. Word keeping went up, not down: 98.2% of documents against v1's 94.5% on the same inputs (and against 96.4% for v1 on the original input format), and 100% on Test B.
- The base model, given the same prompt, did not stay within the document. In 50 of 55 Test A documents and all 30 Test B documents it added more than half again as many words as the source, because it ran on and repeated text. Its list counts are inflated by that repetition and should not be read as good list use.
- An exact match with the gold target is rare for every system (5 of 55 for v2, 2 of 30 on Test B, none for v1). Gold bolds a specific term and makes specific list and paragraph choices, so small differences are expected. Exact match is not the goal. Faithful words and a readable layout are.
- Flesch reading ease is 62.3 for v2 and 62.4 for gold on Test A, against 60.0 for the cue-format wall of text. The difference from the wall is mostly punctuation: the list cue changes where sentences end. We do not claim a readability gain from it.
- A caveat that matters: v2 finds lists because the input carries the cue. A real wall of text with no list punctuation gives it nothing to go on, just as v1 had nothing.

## Pairwise preference (model-judged)

A judge reads two versions of the same document in randomized order and answers which is easier to read and scan. The judge is the base Inkling 2 Mini model on the free tier, sampled at temperature 0. This is model-judged, not human-judged. The judge is not shown the source and does not check word preservation, and it is the same model used as a baseline, so it may favor outputs that look like its own. The first attempt at this test cut the judge's reply off before it answered. This rerun gives the judge enough room to finish, and unparsed replies are counted separately. The table shows how often the left system won.

| Comparison (left vs right) | Test A (55 docs) | Test B (30 docs) |
| --- | --- | --- |
| v2 vs v1 | 90.9% (55 valid) | 86.7% (30 valid) |
| v2 vs base | 40.7% (54 valid) | 48.1% (27 valid, 3 unparsed) |
| v2 vs rules | 100% (55 valid) | 100% (30 valid) |
| v2 vs unformatted wall | 100% (55 valid) | 100% (30 valid) |
| v1 vs base | 27.8% (54 valid) | 28.6% (28 valid) |

Earlier v1 comparison on the original input format (55 documents): v1 vs base 46.2% (52 valid), v1 vs rules 100%, v1 vs unformatted wall 100%, rules vs unformatted wall 98.2%.

What this does and does not show. The judge strongly prefers v2 over v1, the rule-based restyler, and the plain wall. Against the base model the result is close to even. The base model's outputs add lots of bold and bullets, which a model judge appears to like, even though those outputs repeat text and do not keep the original words. We take the v2 vs base result as a tie on looks, and rely on the preservation numbers above for the fact that the base model is not faithful. Human review would be needed to say more.

## Limitations

- Lists were the clear v1 failure (1.3 list items per document against 7.3), because the input gave no sign of them. The File patterns example above is typical of v1. v2 fixes this only when the input carries the list cue.
- Exact word keeping is strong, not perfect. v1 kept every original word on 96.4% of documents on its original input format. v2 kept every word on 98.2% of Test A documents and 100% of Test B. The rule-based restyler kept 100%.
- The held-out sets are small and mostly synthetic. Test A has 55 documents, 50 synthetic and 5 real MIT-licensed documentation chunks from Prettier. Test B has 30 synthetic documents. That limits how far we should generalize, and the real-document part is only five chunks.
- This is a single training recipe. We did not sweep learning rate or train a range of ranks or base models.
- Flesch reading ease cannot show a gain when the task forbids changing words. The 62.4 score matches the source, as it should.
- The pairwise scores are model-judged, not human-judged, and the judge is the same base model used as a baseline. It does not check word preservation.
- The test inputs are built by flattening documents that were themselves generated or restyled by rules, so the task is cleaner than real messy text. Real-world walls of text may be harder.
- This experiment is not a shipping EazyReader feature. A later product path, if any, would be a Mac-only action that uses the user's own key. Nothing here is a claim that a fine-tuned model already ships in the app.
- The LoRA weights are not in this repository (about 1.4 GB each). See the Checkpoints section.

## Checkpoints

- **v2 (the better one).** The LoRA adapter was exported in Hugging Face PEFT format (`adapter_model.safetensors`, 1,484,522,693 bytes). sha256 of the adapter file: `f1e449784a80388a8fedc8f34c0203d2a9e48a29aa7b52a5661039c32ecf31e0`. sha256 of `adapter_config.json`: `7c4821f8f443de1d52d092093c5bdb57bafcfe431bd83b0c28b51852283a86bd`. A copy is kept privately by the author. The sampler checkpoint and the exported weights also stay on Tinker with no expiry.
- **v1.** Only a Tinker sampler checkpoint exists, kept on Tinker with no expiry. Tinker does not allow downloading sampler checkpoints, and no exportable copy was saved for v1, so there is no local copy of v1 weights.
- The weights are not committed here because of their size. If you want them, open an issue.

## Cost

Training, sampling and judging all used the official Tinker free tier, with prefill, sample, and train listed at $0.00 per million tokens for this model ID. A guard in the code refuses any other model ID, and a preflight check stops if billed usage or paid checkpoint storage appears.

Before the v2 run the billing usage endpoint showed no billed usage and checkpoint storage was on the free plan at $0.00 per GB-month. After v1, v2, all evals and the judging, the same endpoint again showed no billed usage ($0.00 estimated), and checkpoint storage was still $0.00 per GB-month, at 5 checkpoints and about 9.6 GB, well inside the free limits of 100 GB and 100 checkpoints. The Tinker API does not expose the prepaid balance, so we report usage, not a balance. Billing data can lag by a few hours.

Official free-tier caveats still apply. Context is limited to 64K. Use is subject to rate limits. Prepaid accounts must have a positive balance to use the free tier, and access was blocked by a billing error until a balance was added.

## Reproducibility

Everything is in this repository. `easyread/` holds the dataset builders (`build.py` for v1, `build_v2.py` for v2), the restyle rules and rule-based baseline (`rules.py`), the metrics (`metrics_er.py`), training (`train_er.py`) and evaluation (`eval_er.py`, `eval_v2.py`). The top level holds an earlier, simpler experiment (Markdown cleanup compared with Prettier and markdownlint) and its helpers. The held-out test sets and the raw evaluation outputs are included under `easyread/data*` and `easyread/results/`. The v2 training set is stored as two halves, `easyread/data_v2/train_part00.jsonl` and `train_part01.jsonl` (concatenate them to get `train.jsonl`), because of upload size limits. It is also rebuilt exactly by `build_v2.py`.

To rerun, on the free-tier model only: install `tinker` and `tinker-cookbook`, clone the MIT sources at the commits listed in `SOURCES.md` into `sources/`, run `easyread/build.py` and then `easyread/build_v2.py` to rebuild the data, then `easyread/train_er.py` (add `--data data_v2 --ver v2` for v2) and `easyread/eval_v2.py`. A `TINKER_API_KEY` environment variable is required for training and model eval. The free-tier assertion will refuse any other model ID.

## License

Code: MIT, see `LICENSE`. The dataset contains excerpts of MIT-licensed documentation from Prettier, markdownlint and markdown-it, with their notices in `THIRD_PARTY_NOTICES.md`, plus synthetic text generated by the scripts here. No user documents were used.
