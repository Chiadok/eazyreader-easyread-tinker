import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from common import FREE_MODEL, EFFORT, assert_free, renderer  # free-tier guard shared with the cleanup task

SYSTEM_ER = (
    "You restyle a wall of text into easy-reading Markdown. Keep EVERY original word, in the same order. Do not add, remove, "
    "reword or reorder any word or fact. Only change layout and markup:\n"
    "- Turn heading phrases into Markdown headings (# title, ## sections, ### subsections) with a clear hierarchy.\n"
    "- Break long paragraphs into short ones of at most 3 sentences.\n"
    "- Turn runs of parallel short items into '- ' bullet lists.\n"
    "- Bold the main key term once per section (first occurrence only).\n"
    "- After the first heading add one line: '> **TL;DR:** ' followed by the first sentence of the first paragraph under each of "
    "the first three headings, copied word for word.\n"
    "Output only the Markdown.")

SYSTEM_V2 = SYSTEM_ER.replace("- Turn runs of parallel short items into '- ' bullet lists.\n",
    "- Lists: in the text, items separated by '; ' with each item starting with a capital letter form a bullet list ('- '); "
    "'(1) ... (2) ...' enumerations form a numbered list ('1. '). A lowercase word after ';' is ordinary prose, not a list. "
    "Keep every item word, drop only the cue punctuation.\n")

def messages(wall, target=None, ver="v1"):
    from tinker_cookbook.renderers import Message
    m = [Message(role="system", content=SYSTEM_V2 if ver == "v2" else SYSTEM_ER), Message(role="user", content=wall)]
    if target is not None: m.append(Message(role="assistant", content=target))
    return m
