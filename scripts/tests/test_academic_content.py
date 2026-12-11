"""Regression checks for the shared website and academic CV records."""
import importlib.util
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("academic", ROOT / "scripts/build_academic_content.py")
ACADEMIC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ACADEMIC)


class AcademicContentTests(unittest.TestCase):
    def setUp(self):
        self.profile = ACADEMIC.read(ROOT / "_data/profile.yml")
        self.experience = ACADEMIC.read(ROOT / "_data/experience.yml")
        self.projects = ACADEMIC.read(ROOT / "_data/projects.yml")
        self.courses = ACADEMIC.read(ROOT / "_data/courses.yml")
        self.studies = ACADEMIC.read(ROOT / "_data/independent_study.yml")
        self.reading = ACADEMIC.read(ROOT / "_data/reading.yml")

    def cv(self, full=False):
        return ACADEMIC.render_cv(self.profile, self.experience, self.projects, self.courses, ACADEMIC.publication_records(), self.studies, self.reading, full)

    def test_grades_and_scopes(self):
        self.assertEqual(len(self.courses), 22)
        self.assertEqual(sum(c.get("grade") is not None for c in self.courses), 18)
        grades = {x["title"]: x.get("grade") for x in self.courses}
        self.assertEqual(grades["Digital Circuits"], 96)
        self.assertEqual(grades["Theory of Motor"], 98)
        self.assertEqual(grades["Intelligent Medical Signal Processing"], 89)
        self.assertIn(r"Digital Circuits \textbf{96}", self.cv())
        self.assertIn(r"Theory of Motor \textbf{98}", self.cv())
        self.assertNotIn(r"Intelligent Medical Signal Processing \textbf{89}", self.cv())
        self.assertIn(r"Intelligent Medical Signal Processing \textbf{89}", self.cv(True))

    def test_independent_reading_and_printable_contacts_in_both_cvs(self):
        for full in (False, True):
            cv = self.cv(full)
            reading = cv.split(r"\section{Independent Reading}", 1)[1].split(r"\section{Skills and Languages}", 1)[0]
            self.assertEqual(reading.strip().splitlines(), [
                r"Dayan and Abbott, \textit{Theoretical Neuroscience}; Sutton and Barto, \textit{Reinforcement Learning: An Introduction}.\par",
                r"Currently reading: Xiao-Jing Wang, \textit{Theoretical Neuroscience: Understanding Cognition}.\par",
            ])
            for value in ["justinzhao-05.github.io", "github.com/JustinZHAO-05", "0009-0003-5342-6611", "/intellectual-journey/"]:
                self.assertIn(value, cv)
            self.assertIn("CASE Summer School" if not full else "(CASE)", cv)
            self.assertIn("95.70/100", cv)

    def test_selected_projects_and_certified_study(self):
        main = self.cv()
        for project in ["Nonholonomic Dead-End Escape", "Eight-Cable-Driven"]:
            self.assertIn(project, main)
        for project in ["MNIST MLP", "SAGIN ML", "VeriRotate", "Q-RIS-UAV"]:
            self.assertNotIn(project, main)
        self.assertEqual(len(self.studies), 4)
        for text in [main, self.cv(True), str(self.studies)]:
            self.assertNotIn("Stanford", text)
            self.assertNotIn("University of Washington", text)

    def test_research_experience_preprints_and_skill_list(self):
        for full in (False, True):
            cv = self.cv(full)
            research = cv.split(r"\section{Research Experience}", 1)[1].split(r"\section{Publications and Preprints}", 1)[0]
            self.assertIn("computational modeling of circadian clock networks using coupled oscillator dynamics", research)
            self.assertIn("Temporal Persistence of Perceptual Inference" if full else "Neuromatch Academy Computational Neuroscience", research)
            self.assertIn("NeoScholar Program \u2014 Supervised by Prof. Sen Wang (Imperial College London).", research)
            self.assertNotIn("Research supervised by Prof. Sen Wang;", research)
            self.assertIn("Zenodo preprint", cv)
            self.assertIn("10.5281/zenodo.24306356", cv)
            self.assertIn("arXiv preprint", cv)
            self.assertIn("10.48550/arXiv.2610.25898", cv)
            self.assertIn(r"\href{https://github.com/JustinZHAO-05/HP-GSBS}{GitHub}", cv)
            self.assertIn("Intelligent Medical Signal Processing coursework", cv)

    def test_skills_and_languages_in_both_cvs(self):
        for full in (False, True):
            skills = self.cv(full).split(r"\section{Skills and Languages}", 1)[1]
            self.assertEqual(skills.strip().splitlines(), [
                r"\skillrow{Computational Modeling}{Neural dynamical systems, latent-state modeling, statistical analysis, and numerical methods.}",
                r"\skillrow{Neural Data Analysis}{EEG and longitudinal calcium imaging data.}",
                r"\skillrow{Programming and Engineering}{Python, PyTorch, C++, MATLAB; robotics and control.}",
                r"\skillrow{Languages}{Chinese (native); English (IELTS Overall 7.5).}",
            ])

    def test_main_cv_publications_and_neuromatch_project(self):
        first, second = self.cv().split(r"\newpage", 1)
        self.assertIn("Gaokao or internal university selection", first)
        self.assertIn("two years of shared training in mathematics, physics, and engineering", first)
        self.assertIn("I chose Automation as my major in Year 3.", first)
        self.assertIn("From robots to minds: read my intellectual journey.", first)
        for pub in ACADEMIC.publication_records():
            self.assertIn(ACADEMIC.tex(pub["title"]), first)
            self.assertIn(ACADEMIC.link(pub["paperurl"], pub["title"]), first)
            if not pub.get("doi_pending"):
                self.assertIn(ACADEMIC.link(pub["doiurl"], "DOI"), first)
            self.assertNotIn("}{" + pub["doi"] + "}", first)
        self.assertTrue(second.lstrip().startswith(r"\section{Selected Research and Projects}"))
        self.assertIn("Temporal Persistence of Perceptual Inference", second)
        self.assertIn(ACADEMIC.link(self.profile["website"] + "research/temporal-persistence/", "Project"), second)
        self.assertIn(ACADEMIC.link("https://youtu.be/NiODNrcgzmI", "Presentation"), second)

    def test_observation_uses_zenodo_concept_doi(self):
        doi = "10.5281/zenodo.24306356"
        observation = next(p for p in ACADEMIC.publication_records() if p["doi"] == doi)
        self.assertEqual(observation["kind"], "preprint")
        self.assertEqual(observation["author_names"], ["Yanzhe Zhao"])
        self.assertEqual(observation["paperurl"], "https://doi.org/" + doi)
        self.assertEqual(observation["status"], "With referees at Physical Review E")
        self.assertNotIn("version", observation)
        self.assertIn(doi, (ROOT / observation["bibtexurl"].lstrip("/")).read_text(encoding="utf-8"))
        self.assertIn(ACADEMIC.link(observation["doiurl"], doi), self.cv(full=True))
        for full in (False, True):
            self.assertIn(r"\textit{With referees at Physical Review E}", self.cv(full))
        project = next(p for p in self.projects if p.get("detail") == observation["researchurl"])
        self.assertEqual(project["links"]["paper"], observation["doiurl"])
        self.assertEqual(project["status"], observation["status"])

    def test_arxiv_preprints_use_version_independent_links(self):
        pubs = {p["doi"]: p for p in ACADEMIC.publication_records()}
        self.assertEqual(list(pubs)[:2], ["10.48550/arXiv.2611.28799", "10.48550/arXiv.2611.27762"])
        self.assertEqual(pubs["10.48550/arXiv.2611.28799"]["title"], "Recurrent thalamocortical dynamics coordinate the preservation, use and integration of sensory history")
        hp_gsbs = pubs["10.48550/arXiv.2610.25898"]
        project = next(p for p in self.projects if p.get("detail") == hp_gsbs["researchurl"])
        self.assertEqual(project["links"]["paper"], hp_gsbs["paperurl"])
        for arxiv_id, status in (
            ("2611.28799", "Submitted to PLOS Computational Biology"),
            ("2611.27762", "Submitted to Computational Brain & Behavior"),
            ("2610.25898", "Under review at Neuroinformatics"),
        ):
            pub = pubs["10.48550/arXiv." + arxiv_id]
            paperurl = "https://arxiv.org/abs/" + arxiv_id
            self.assertEqual(pub["preprint_server"], "arXiv")
            self.assertEqual(pub["status"], status)
            self.assertNotIn("version", pub)
            self.assertFalse(pub.get("doi_pending"))
            self.assertEqual(pub["paperurl"], paperurl)
            bib = (ROOT / pub["bibtexurl"].lstrip("/")).read_text(encoding="utf-8")
            self.assertIn("title={" + pub["title"] + "}", bib)
            self.assertIn(pub["doi"], bib)
            self.assertIn("url={" + paperurl + "}", bib)
            for full in (False, True):
                cv = self.cv(full)
                self.assertIn(ACADEMIC.link(paperurl, pub["title"]), cv)
                self.assertIn(r"\textit{" + ACADEMIC.tex(pub["status"]) + "}", cv)
                self.assertIn(ACADEMIC.link(pub["doiurl"], pub["doi"] if full else "DOI"), cv)

    def test_contribution_statements_only_for_coauthored_papers(self):
        pubs = ACADEMIC.publication_records()
        for pub in pubs:
            self.assertEqual(bool(pub.get("contribution")), len(pub["author_names"]) > 1)
        for full in (False, True):
            cv = self.cv(full)
            self.assertEqual(cv.count("Contribution: "), 3)
            for pub in pubs:
                if pub.get("contribution"):
                    self.assertIn(ACADEMIC.tex("Contribution: " + pub["contribution"]), cv)

    def test_essay_chapters_and_anonymization(self):
        metadata = ACADEMIC.read(ROOT / "_data/essay.yml")
        for language in ("en", "zh"):
            body = (ROOT / f"_includes/journey-essay-{language}.md").read_text(encoding="utf-8")
            self.assertEqual(len(metadata[language]["chapters"]), 5)
            self.assertEqual([chapter["id"] for chapter in metadata[language]["chapters"]], [f"{language}-{i}" for i in range(1, 6)])
            for chapter in metadata[language]["chapters"]:
                self.assertTrue(any(line.startswith("### ") and line.endswith(" {#" + chapter["id"] + "}") for line in body.splitlines()))
        self.assertIn("a close relative", (ROOT / "_includes/journey-essay-en.md").read_text(encoding="utf-8"))
        self.assertIn("一位亲人", (ROOT / "_includes/journey-essay-zh.md").read_text(encoding="utf-8"))

    def test_timeline_links_have_no_empty_values(self):
        journey = yaml.safe_load((ROOT / "_data/journey.yml").read_text(encoding="utf-8"))
        self.assertEqual(len(journey), 7)
        for node in journey:
            self.assertTrue(node["dates"])
            self.assertTrue(node["summary"])
            for link in node["links"]:
                self.assertTrue(link["url"])
                self.assertTrue(link["label"])


if __name__ == "__main__":
    unittest.main()
