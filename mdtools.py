"""Python wrapper around tools/mdtools.mjs (markdownlint + Prettier)."""
import json, subprocess, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent

def run(texts, ops, chunk=400):
    """Apply ops (list of 'prettier'|'fix'|'lint') to each text. Returns list of dicts."""
    res = []
    for i in range(0, len(texts), chunk):
        batch = [{"id": i + j, "text": t, "ops": ops} for j, t in enumerate(texts[i:i + chunk])]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(batch, f)
        p = subprocess.run(["node", str(ROOT / "tools/mdtools.mjs"), f.name],
                           capture_output=True, text=True, cwd=ROOT, check=True)
        pathlib.Path(f.name).unlink()
        res.extend(json.loads(p.stdout))
    return res
