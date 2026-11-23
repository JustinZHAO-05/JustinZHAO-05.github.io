"""Generate TeX bodies, JSON CV and project routes from shared academic records."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
import yaml

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def tex(value):
    table = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(table.get(c, c) for c in str(value))


def link(url, label):
    return r"\href{" + url + "}{" + tex(label) + "}"


def section(title):
    return r"\section{" + tex(title) + "}\n"


def entry(title, dates="", institution="", text=""):
    return (r"\cvheading{" + tex(title) + "}{" + tex(dates) + "}\n"
            + (r"\textit{" + tex(institution) + "}\\par\n" if institution else "")
            + (tex(text) + "\\par\n" if text else ""))


def bullets(items):
    return "\\begin{itemize}\n" + "\n".join(r"\item " + tex(x) for x in items) + "\n\\end{itemize}\n"


def publication_records():
    records = []
    for path in sorted((ROOT / "_publications").glob("*.md")):
        data = yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])
        data.setdefault("year", str(data["date"])[:4])
        records.append(data)
    return sorted(records, key=lambda record: str(record["date"]), reverse=True)


def render_cv(p, experience, projects, courses, pubs, studies, reading, full):
    e = p["education"]
    lab = next(x for x in experience if x["id"] == "qin-lab")
    nma = next(x for x in experience if x["id"] == "neuromatch")
    nma_project = next(x for x in projects if x["id"] == nma["project_id"])
    imperial = next(x for x in experience if x["id"] == "imperial-research")
    contacts = []
    for key, label in [("website", "Website"), ("github", "GitHub"), ("orcid", "ORCID")]:
        url = urlsplit(p[key])
        display = url.path.strip("/") if key == "orcid" else url.netloc + url.path.rstrip("/")
        contacts.append(tex(label) + ": " + link(p[key], display))
    contact_lines = contacts[0] + r"\\ " + r"\quad ".join(contacts[1:])
    out = (r"\cvheader{" + tex(p["name"]) + "}{" + tex(p["fields"]) + "}{" + tex(p["secondary_field"]) + "}{" + tex(p["email"]) + "}{" + contact_lines + "}\n")
    out += section("Research Interests") + tex(p["interests"] + " " + p["trajectory"]) + "\\par\n"
    journey_url = p["website"].rstrip("/") + p["journey"]
    journey_label = "Intellectual journey and research philosophy: " + urlsplit(p["website"]).netloc + p["journey"] if full else "From robots to minds: read my intellectual journey."
    out += r"\contactline{" + link(journey_url, journey_label) + "}\n"
    out += section("Education") + entry(e["institution"], e["dates"], e["degree"] + ", " + e["school"])
    out += tex(e["track"] + ". " + e["short_description"]) + "\\par\n"
    out += "\\begin{tabularx}{\\linewidth}{@{}lXX@{}}\n"
    out += r" & \textbf{Overall} & \textbf{Year 3 (Automation)} \\" + "\n"
    for label, key in [("Rank", "rank"), ("Weighted average", "average"), ("GPA", "gpa")]:
        overall = e["overall"][key] + (", " + e["overall"]["percentile"] if key == "rank" else "")
        out += tex(label) + " & " + tex(overall) + " & " + tex(e["year3"][key]) + r" \\" + "\n"
    out += "\\end{tabularx}\n" + section("Research Experience")
    out += entry(lab["title"], lab["dates"], lab["institution"]) + bullets(lab["bullets"])
    nma_url = p["website"].rstrip("/") + nma["project"]
    if full:
        out += entry(nma_project["title"], nma["dates"], nma["institution"] + ", " + nma["team"])
        out += tex(nma["research_summary"]) + " " + link(nma_url, "Project") + ".\\par\n"
    else:
        out += entry(nma["institution"] + " " + nma["title"], nma["dates"], text=nma["research_summary"])
    out += entry(imperial["title"], imperial["dates"], imperial["institution"], imperial["summary"])
    out += section("Publications and Preprints")
    for kind, title in [("preprint", "Preprints"), ("published", "Peer-reviewed publication")]:
        compact_group = not full and kind == "published"
        out += r"\pubgroup" + ("[4]" if compact_group else "") + "{" + title + "}\n"
        for pub in pubs:
            if pub.get("kind", "published") != kind:
                continue
            authors = tex(pub["authors"]).replace("Yanzhe Zhao", r"\textbf{Yanzhe Zhao}")
            if not compact_group:
                out += r"\needspace{4\baselineskip}" + "\n"
            out += authors + ". " + link(pub.get("paperurl", pub["doiurl"]), pub["title"]) + ". " + tex(pub["year"]) + ". "
            if kind == "preprint":
                if pub.get("status"):
                    out += r"\textit{" + tex(pub["status"]) + "}." + (r"\newline " if full else " ")
                venue = tex(pub["preprint_server"] + " preprint")
                version = tex(pub["version"]) if pub.get("version") else ""
                code = link(pub["codeurl"], "GitHub") if pub["preprint_server"] == "arXiv" and pub.get("codeurl") else ""
                doi_pending = pub.get("doi_pending")
                if full:
                    doi = tex(pub["doi"]) if doi_pending else link(pub["doiurl"], pub["doi"])
                    out += venue + (" (" + version + ")" if version else "") + ". DOI: " + doi
                    if code:
                        out += " / " + code
                else:
                    identifiers = "; ".join(x for x in (version, "" if doi_pending else link(pub["doiurl"], "DOI"), code) if x)
                    out += venue + (" (" + identifiers + ")" if identifiers else "") + "."
            else:
                out += "CSAI 2025, ACM, pp. 126-131. " + link(pub["doiurl"], "DOI")
            if pub.get("contribution"):
                out += r"\newline " + tex("Contribution: " + pub["contribution"])
            out += "\\par\\smallskip\n" if full else "\\par\n"
    out += "\\needspace{6\\baselineskip}\n" if full else "\\newpage\n"
    out += section("Research and Project Portfolio" if full else "Selected Research and Projects")
    for project in projects if full else []:
        course = project.get("coursework")
        context = course + " coursework" if course else project.get("subtitle", project["category"])
        out += r"\needspace{8\baselineskip}" + "\n"
        out += entry(project["title"], "2026" if project.get("featured") else "", context)
        text = project.get("results", project["summary"])
        out += tex(project["role"] + " " + text) + " " + link(project["links"]["github"], "Code")
        for key, label in [("paper", "Paper"), ("video", "Presentation")]:
            if project["links"].get(key):
                out += " / " + link(project["links"][key], label)
        out += ".\\par\n"
        out += tex("Methods: " + project["methods"]) + "\\par\n"
    if not full:
        out += entry(nma_project["title"], "2026", nma_project["subtitle"])
        out += tex("Compared latent-state models of perceptual inference using run-level cross-validation on 83,210 judgments from 12 participants.")
        out += " " + " / ".join([link(nma_url, "Project"), link(nma_project["links"]["github"], "Code"), link(nma["video"], "Presentation")]) + ".\\par\n"
        out += entry(p["neural_project"]["title"], text=p["neural_project"]["summary"]) + link(p["neural_project"]["url"], "Code and reports") + "\\par\n"
        for project in projects:
            if project.get("main_cv"):
                out += entry(project["title"], text=project["role"] + " " + project["summary"]) + link(project["links"]["github"], "Code and documentation") + "\\par\n"
    if full:
        out += section("Research Training and Summer Schools")
        out += entry("Computational Neuroscience", "Jul 2026", "Neuromatch Academy", nma["summary"])
        out += link(nma["certificate"], "Certificate") + "\\par\n"
        for exp in experience:
            if exp["kind"] == "earlier":
                out += entry(exp["title"], exp["dates"], exp["institution"], exp["summary"])
        out += section("Additional Certified Coursework")
        for course in studies:
            description = course["summary"] + (" Overall score: " + course["grade"] + "." if course.get("grade") else "")
            out += entry(course["title"], course["date"], course["institution"], description)
            out += link(course["certificate"], course["status"]) + "\\par\n"
    else:
        out += section("Research Training and Additional Coursework")
        out += r"\skillrow{Neuromatch Academy, Jul 2026}{Computational Neuroscience interactive track and project (128 hours). " + link(nma["certificate"], "Certificate") + ".}\n"
        bristol = next(x for x in experience if x["id"] == "bristol")
        manipulation = next(x for x in experience if x["id"] == "manipulation-training")
        out += r"\skillrow{University of Bristol, " + tex(bristol["dates"]) + "}{CASE Summer School: scientific computing, satellite-control simulation, and Arduino/networked sensing projects.}\n"
        out += r"\skillrow{NeoScholar, 2024-2025}{Robotic Manipulation (" + tex(manipulation["grade"]) + "); Robot Perception, Localization and Navigation (audit). Taught by Adam Spiers and Sen Wang, Imperial College London.}\n"
        certificates = [tex(x["short_institution"]) + ": " + link(x["certificate"], "Foundations of Signals and Systems" if x["id"] == "padova-signals" else x["title"]) + (" (" + tex(x["grade"]) + ")" if x.get("grade") else "") for x in studies if x["main_cv"]]
        out += r"\skillrow{Certified coursework, 2025}{" + "; ".join(certificates) + ".}\n"
    out += section("Selected Coursework")
    for group in dict.fromkeys(c["cluster"] for c in courses):
        if group == "Additional Engineering Coursework" and not full:
            continue
        values = [tex(c["title"]) + (r" \textbf{" + str(c["grade"]) + "}" if c.get("grade") is not None and (full or c.get("main_cv_grade", True)) else "") for c in courses if c["cluster"] == group]
        out += r"\coursegroup{" + tex(group) + "}{" + "; ".join(values) + ".}\n"
    out += section("Independent Reading")
    if full:
        for book in reading:
            out += link(book["url"], book["title"]) + ". " + tex(book["authors"] + ". " + book["status"] + ". " + book["theme"]) + "\\par\n"
    else:
        for status, label in [("Studied", "Studied"), ("Currently reading", "Currently reading")]:
            books = [tex(b["cv_authors"]) + ", " + r"\textit{" + tex(b["short_title"]) + "}" for b in reading if b["status"] == status]
            out += r"\skillrow{" + label + "}{" + "; ".join(books) + ".}\n"
    out += section("Skills and Languages")
    for skill in p["skills"]:
        out += r"\skillrow{" + tex(skill["title"]) + "}{" + tex(skill["text"]) + "}\n"
    return out + r"\skillrow{Languages}{Chinese (native); English: " + tex(p["ielts"]) + ".}\n"


def build(cv_dir):
    p = read(ROOT / "_data/profile.yml")
    experience = read(ROOT / "_data/experience.yml")
    courses = read(ROOT / "_data/courses.yml")
    studies = read(ROOT / "_data/independent_study.yml")
    reading = read(ROOT / "_data/reading.yml")
    projects = sorted(read(ROOT / "_data/projects.yml"), key=lambda x: x["priority"])
    pubs = publication_records()
    generated = cv_dir / "generated"
    generated.mkdir(parents=True, exist_ok=True)
    for variant in ("main", "full"):
        (generated / f"{variant}.tex").write_text(render_cv(p, experience, projects, courses, pubs, studies, reading, variant == "full"), encoding="utf-8")
    detail_dir = ROOT / "_pages/research"
    detail_dir.mkdir(parents=True, exist_ok=True)
    for project in projects:
        route = project.get("detail", "/projects/" + project["id"].lower() + "/")
        metadata = {"layout": "research", "title": project["title"], "permalink": route, "project_id": project["id"], "author_profile": False}
        (detail_dir / (project["id"].lower() + ".md")).write_text("---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---\n", encoding="utf-8")
    e = p["education"]
    cv = {
        "basics": {"name": p["name"], "label": p["fields"] + " | " + p["secondary_field"], "image": p["website"].rstrip("/") + p["portrait"], "email": p["email"], "url": p["website"], "summary": p["intro"] + " " + p["interests"], "profiles": [{"network": "GitHub", "url": p["github"]}, {"network": "ORCID", "url": p["orcid"]}]},
        "education": [{"institution": e["institution"], "area": "Automation", "studyType": "B.Eng.", "startDate": e["start"], "endDate": e["graduation"], "gpa": e["overall"]["gpa"], "courses": [c["title"] + (": " + str(c["grade"]) if c.get("grade") is not None else "") for c in courses], "summary": "Overall: " + ", ".join(e["overall"].values()) + "; Year 3: " + ", ".join(e["year3"].values())}],
        "work": [{"name": x["institution"], "position": x["title"], "startDate": x.get("start", ""), "endDate": x.get("end", ""), "summary": x["summary"], "highlights": x.get("bullets", [])} for x in experience if x["kind"] == "research"],
        "certificates": [{"name": "Computational Neuroscience - interactive track and course project (128 hours)", "date": "2026-07-25", "issuer": "Neuromatch Academy", "url": next(x for x in experience if x["id"] == "neuromatch")["certificate"]}],
        "publications": [{"name": x["title"], "publisher": x.get("status", x["venue"]), "releaseDate": str(x["date"]), "url": x.get("paperurl", x["doiurl"]), "doi": x["doi"], "codeUrl": x.get("codeurl"), "summary": x["excerpt"]} for x in pubs],
        "portfolio": [{"name": x["title"], "url": p["website"].rstrip("/") + x.get("detail", "/projects/" + x["id"].lower() + "/"), "summary": x["summary"]} for x in projects],
        "skills": [{"name": x["title"], "keywords": [x["text"]]} for x in p["skills"]],
        "languages": [{"language": "Chinese", "fluency": "Native"}, {"language": "English", "fluency": p["ielts"]}],
        "interests": [{"name": "Research", "keywords": [p["interests"]]}], "references": [], "presentations": [], "teaching": []}
    cv["basics"]["summary"] += " " + p["trajectory"]
    cv["basics"]["profiles"].append({"network": "Intellectual Journey", "url": p["website"].rstrip("/") + p["journey"]})
    cv["certificates"].extend({"name": x["title"], "date": x["date"], "issuer": x["institution"], "url": x["certificate"]} for x in studies)
    cv["training"] = [x for x in experience if x["kind"] != "research"]
    cv["reading"] = reading
    (ROOT / "_data/cv.json").write_text(json.dumps(cv, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated two TeX bodies, JSON CV, and {len(projects)} project routes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cv-dir", type=Path, default=ROOT.parent / "CV")
    build(parser.parse_args().cv_dir)
