"""Import a bilingual essay, preserving prose and stable navigation anchors."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Expected exactly one occurrence of an approved anonymization.")
    return text.replace(before, after, 1)


def prepare(source, replacements):
    original = source.read_text(encoding="utf-8-sig")
    markers = list(re.finditer(r"^(?:## +|\*\*)(English Version|中文版)(?:\*\*)?[ \t]*$", original, re.M))
    if len(markers) != 2 or len({marker[1] for marker in markers}) != 2:
        raise ValueError("The source must contain both approved language sections.")
    sections = {}
    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(original)
        sections[marker[1]] = original[marker.end():end].strip().removesuffix("\n---").rstrip()
    result = {}
    metadata = {}
    for language, label, section_id in [("en", "English Version", "english"), ("zh", "中文版", "chinese")]:
        body = sections[label]
        for before, after in replacements.get(language, []):
            body = replace_once(body, before, after)
        lines = body.splitlines()
        title_match = re.fullmatch(r"# (.+)|\*\*(.+)\*\*", lines[0]) if lines else None
        if not title_match:
            raise ValueError(f"Expected an essay title in {language}.")
        title = title_match[1] or title_match[2]
        lines[0] = f"## {title} {{#{section_id}}}"
        chapters = []
        pattern = r"[1-5]\. .+" if language == "en" else r"[一二三四五]、.+"
        for index, line in enumerate(lines):
            match = re.fullmatch(r"### (.+)|\*\*(.+)\*\*", line)
            chapter_title = (match[1] or match[2]) if match else ""
            if re.fullmatch(pattern, chapter_title):
                chapter_id = f"{language}-{len(chapters) + 1}"
                lines[index] = f"### {chapter_title} {{#{chapter_id}}}"
                chapters.append({"id": chapter_id, "title": chapter_title.replace("*", "")})
        if len(chapters) != 5:
            raise ValueError(f"Expected five chapters in {language}.")
        result[ROOT / f"_includes/journey-essay-{language}.md"] = "\n".join(lines) + "\n"
        metadata[language] = {"title": title, "chapters": chapters}
    result[ROOT / "_data/essay.yml"] = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--replacements", type=Path, help="Optional approved JSON replacements; keep outside the public repository.")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    replacements = json.loads(args.replacements.read_text(encoding="utf-8")) if args.replacements else {}
    for target, content in prepare(args.source, replacements).items():
        if args.check:
            if target.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Essay preservation check failed: {target.name}")
        else:
            target.write_text(content, encoding="utf-8")
    print("Bilingual essay checked: five chapters per language with stable heading anchors.")
