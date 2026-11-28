"""Shared Tinker settings and prompt rendering. Free tier ONLY."""
FREE_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.0  # no reasoning tokens; deterministic rewrite task
SYSTEM = ("You clean up Markdown. Return the same document as clean, well-formed CommonMark: ATX headings with one space, "
          "'-' bullets, sequential ordered lists, consistent indentation, aligned pipe tables, valid link syntax, "
          "backtick fences, no trailing whitespace, single blank lines between blocks, one final newline. "
          "Do not add, remove, reorder, or reword any text. Output only the Markdown.")

def assert_free(model_id: str):
    """Hard guard: refuse any model id other than the documented $0 free-tier id."""
    if model_id != FREE_MODEL:
        raise SystemExit(f"REFUSING: {model_id!r} is not the free-tier model {FREE_MODEL!r} ($0 cap).")

def messages(md_input, target=None):
    from tinker_cookbook.renderers import Message
    m = [Message(role="system", content=SYSTEM), Message(role="user", content=md_input)]
    if target is not None:
        m.append(Message(role="assistant", content=target))
    return m

def renderer():
    from tinker_cookbook.tokenizer_utils import get_tokenizer
    from tinker_cookbook.renderers.tml_v0 import TmlV0Renderer
    return TmlV0Renderer(get_tokenizer(FREE_MODEL))
