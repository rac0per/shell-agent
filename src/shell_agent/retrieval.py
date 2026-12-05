"""Retrieve small, source-linked procedural notes from the installed package."""
from functools import lru_cache
from importlib.resources import files
import json
import re


@lru_cache
def references():
    return json.loads(files("shell_agent").joinpath("references.json").read_text(encoding="utf-8"))


def retrieve(question, system):
    text = question.casefold()
    matches = []
    for note in references():
        if note["platform"] not in ("any", system):
            continue
        score = sum(bool(re.search(r"\b" + re.escape(term) + r"\b", text))
                    if term.isascii() else term in text for term in note["terms"])
        if score:
            matches.append((score, note))
    matches.sort(key=lambda item: item[0], reverse=True)
    return [note for _, note in matches[:2]]
