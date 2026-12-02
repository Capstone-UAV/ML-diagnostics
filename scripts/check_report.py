"""Check the Final Design Report (README.md) before tagging.

Checks: abstract length (at most 400 ASCII characters), the ten official section titles in order,
every relative link and image resolves, and the traceability matrix has no orphans in either
direction (requirements, components, test cases). Run from anywhere:

    python scripts/check_report.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLES = ["Team Names and Project Abstract", "Project Description", "User Stories and Design Diagrams",
          "Project Tasks and Timeline", "ABET Concerns Essay", "PPT Slideshow", "Self-Assessment Essays",
          "Professional Biographies", "Budget", "Appendix"]
COMPONENTS = ["C1 Sensor Acquisition Node", "C2 Stream Ingest", "C3 Test Run Controller", "C4 Run Recorder",
              "C5 Feature Extractor", "C6 Anomaly Scorer & Verdict", "C7 Model Trainer", "C8 Operator Console",
              "G1 Authentication and authorization", "G2 Notifications", "G3 Configuration", "G4 Logging",
              "G5 FcLink"]
errors = []


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def slug(heading):
    # GitHub anchor rule: lowercase, drop punctuation except hyphens and spaces, spaces to hyphens
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return s.replace(" ", "-")


readme = read("README.md")

# 1. Abstract
m = re.search(r"\*\*Abstract\.\*\*\s*\n\n(.+?)\n", readme)
abstract = m.group(1).strip() if m else ""
if not abstract:
    errors.append("abstract not found")
elif not abstract.isascii():
    errors.append("abstract has non-ASCII characters")
elif len(abstract) > 400:
    errors.append(f"abstract is {len(abstract)} characters, limit 400")
print(f"abstract: {len(abstract)} ASCII characters")

# 2. Section titles in order, and the table of contents points at them
heads = re.findall(r"^## (\d+)\. (.+)$", readme, flags=re.M)
if [t for _, t in heads] != TITLES or [int(n) for n, _ in heads] != list(range(1, 11)):
    errors.append(f"section titles differ from the official ten: {heads}")
anchors = {slug(h) for h in re.findall(r"^#+ (.+)$", readme, flags=re.M)}
toc = re.findall(r"^\d+\. \[(.+?)\]\(#(.+?)\)", readme, flags=re.M)
if [t for t, _ in toc] != TITLES:
    errors.append("table of contents titles differ from the official ten")
for _, a in toc:
    if a not in anchors:
        errors.append(f"table of contents anchor #{a} has no heading")
print(f"sections: {len(heads)}, table of contents entries: {len(toc)}")

# 3. Relative links and images in every committed markdown file this report links
checked = 0
for rel in ["README.md", "Test_Plan.md", "Requirements_Document.md", "Technical_Specification.md"]:
    text = read(rel)
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, anchor = target.partition("#")
        if path == "":
            if rel == "README.md" and anchor not in anchors:
                errors.append(f"{rel}: anchor #{anchor} missing")
            continue
        checked += 1
        full = os.path.normpath(os.path.join(ROOT, os.path.dirname(rel), path))
        if not os.path.exists(full):
            errors.append(f"{rel}: link target missing: {target}")
        elif anchor and path.endswith(".md"):
            other = read(os.path.relpath(full, ROOT))
            if anchor not in {slug(h) for h in re.findall(r"^#+ (.+)$", other, flags=re.M)}:
                errors.append(f"{rel}: anchor #{anchor} missing in {path}")
print(f"relative links checked: {checked}")

# 4. Traceability
reqs = read("Requirements_Document.md")
req_ids = sorted(set(re.findall(r"^\| ((?:REQ|NFR|CON)-\d\d) \|", reqs, flags=re.M)))
matrix = readme.split("### 3.7 Traceability matrix")[1].split("**Reverse check.**")[0]
rows = re.findall(r"^\| ((?:REQ|NFR|CON)-\d\d) \|(.+)$", matrix, flags=re.M)
row_ids = [r for r, _ in rows]
for rid in req_ids:
    if rid not in row_ids:
        errors.append(f"requirement {rid} missing from the matrix")
for rid in row_ids:
    if rid not in req_ids:
        errors.append(f"matrix row {rid} is not in the Requirements Document")
matrix_tcs = set()
for rid, rest in rows:
    cells = [c.strip() for c in rest.split("|")]
    tcs = re.findall(r"TC-\d{3}", cells[2])
    if not tcs:
        errors.append(f"{rid} has no test case")
    if "Withdrawn" not in cells[0] and not any(c.split(" ")[0] in cells[1] for c in COMPONENTS):
        errors.append(f"{rid} has no design component")
    matrix_tcs.update(tcs)
plan = read("Test_Plan.md")
plan_tcs = set(re.findall(r"^\| (TC-\d{3}) \|", plan, flags=re.M))
for tc in sorted(plan_tcs - matrix_tcs):
    errors.append(f"test case {tc} in Test_Plan.md traces to no requirement (orphan)")
for tc in sorted(matrix_tcs - plan_tcs):
    errors.append(f"test case {tc} in the matrix is not in Test_Plan.md")
for comp in COMPONENTS:
    if comp not in matrix:
        errors.append(f"component {comp} traces to no requirement (orphan)")
    for rel in ["Technical_Specification.md", "Design_Diagrams/D2_Detailed_Design.md"]:
        if comp.split(" (")[0] not in read(rel):
            errors.append(f"component name '{comp}' not found in {rel}")
print(f"requirements: {len(req_ids)}, matrix rows: {len(rows)}, test cases: {len(plan_tcs)}, "
      f"components: {len(COMPONENTS)}")

if errors:
    print("\nFAILED")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("\nOK: no orphans, all links resolve, abstract within limit")
