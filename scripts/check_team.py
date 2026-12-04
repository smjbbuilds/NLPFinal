"""Validate the Claude Code agent team: agents, skills and knowledge folders.

Usage: python scripts/check_team.py   (exits 1 on any error)
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENTS = ROOT / ".claude" / "agents"
SKILLS = ROOT / ".claude" / "skills"
KNOWLEDGE = ROOT / "knowledge"
MODELS = {"opus", "sonnet", "haiku", "fable", "inherit"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None, text
    end = text.index("\n---", 4)
    fm, key = {}, None
    for line in text[4:end].splitlines():
        if re.match(r"^\s+- ", line) and key:
            fm.setdefault(key, []).append(line.strip()[2:].strip())
        elif ":" in line and not line.startswith(" "):
            key, val = line.split(":", 1)
            key = key.strip()
            fm[key] = val.strip() if val.strip() else []
    return fm, text[end + 4:]


def main():
    errors = []
    skill_names = set()
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        fm, _ = frontmatter(d / "SKILL.md") if (d / "SKILL.md").exists() else (None, "")
        if fm is None:
            errors.append(f"skill {d.name}: missing SKILL.md or frontmatter")
            continue
        if fm.get("name") != d.name:
            errors.append(f"skill {d.name}: name '{fm.get('name')}' != folder")
        if not fm.get("description") or len(fm["description"]) > 1536:
            errors.append(f"skill {d.name}: description missing or > 1536 chars")
        skill_names.add(d.name)

    used = set()
    for f in sorted(AGENTS.glob("*.md")):
        fm, body = frontmatter(f)
        if fm is None:
            errors.append(f"agent {f.name}: no frontmatter on line 1")
            continue
        name = fm.get("name", "")
        if not name or ":" in name or name.startswith("-") or not fm.get("description"):
            errors.append(f"agent {f.name}: invalid name/description")
        if fm.get("model") not in MODELS:
            errors.append(f"agent {name}: model '{fm.get('model')}' not in {sorted(MODELS)}")
        for s in fm.get("skills") or []:
            used.add(s)
            if s not in skill_names:
                errors.append(f"agent {name}: unknown skill '{s}'")
        if "consult-knowledge" not in (fm.get("skills") or []):
            errors.append(f"agent {name}: must preload consult-knowledge")
        if f"knowledge/{name}/" not in body:
            errors.append(f"agent {name}: body must tell it to read knowledge/{name}/")
        kdir = KNOWLEDGE / name
        if not (kdir / "README.md").exists():
            errors.append(f"agent {name}: missing knowledge/{name}/README.md")
        notes = [n for n in kdir.glob("*.md") if n.name != "README.md"] if kdir.exists() else []
        if len(notes) < 2:
            errors.append(f"agent {name}: knowledge folder has {len(notes)} notes (need >= 2)")
        for n in notes:
            if "http" not in n.read_text(encoding="utf-8"):
                errors.append(f"knowledge {name}/{n.name}: no source link")
        print(f"ok  {name:26} model={fm.get('model'):7} skills={len(fm.get('skills') or [])} notes={len(notes)}")

    for s in sorted(skill_names - used):
        errors.append(f"skill {s}: not used by any agent")
    for e in errors:
        print("ERR", e)
    print(f"{len(list(AGENTS.glob('*.md')))} agents, {len(skill_names)} skills, {len(errors)} errors")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
