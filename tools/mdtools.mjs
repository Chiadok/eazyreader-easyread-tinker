// Batch Markdown helper. stdin: JSON array of {id, text, ops:[...]}; ops run in order.
// ops: "prettier" (format), "fix" (markdownlint auto-fix), "lint" (count errors, no change).
// stdout: JSON array of {id, text, errors, rules}.
import { readFileSync } from "node:fs";
import { lint as lintSync } from "markdownlint/sync";
import { applyFixes } from "markdownlint";
import * as prettier from "prettier";
const config = JSON.parse(readFileSync(new URL("./lint_config.json", import.meta.url)));
const input = JSON.parse(readFileSync(process.argv[2], "utf8"));
function runLint(text) {
  const r = lintSync({ strings: { s: text }, config });
  return r.s;
}
const out = [];
for (const item of input) {
  let text = item.text;
  let errors = null, rules = null, failed = null;
  for (const op of item.ops) {
    try {
      if (op === "prettier") text = await prettier.format(text, { parser: "markdown", proseWrap: "preserve" });
      else if (op === "fix") text = applyFixes(text, runLint(text));
      else if (op === "lint") { const e = runLint(text); errors = e.length; rules = [...new Set(e.map(x => x.ruleNames[0]))]; }
    } catch (err) { failed = String(err).slice(0, 200); }
  }
  out.push({ id: item.id, text, errors, rules, failed });
}
process.stdout.write(JSON.stringify(out));
