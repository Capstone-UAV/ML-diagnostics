# AeroSense: Acoustic-Based UAV Health Monitoring & Flight System Integration

## 1. Overview

AeroSense is a pre-flight diagnostic station for quadcopters. The drone is clamped in a netted test rig, a laptop commands the flight controller (CubePilot, PX4) to spin the motors through five operating conditions, and an ESP32 records one microphone and one vibration sensor at each motor location. A 1D CNN autoencoder trained only on healthy hardware scores each location and returns **SAFE TO FLY**, **FAULT DETECTED** at a named location, or **TEST INCOMPLETE** with a reason. The same station records labeled runs to retrain the model.

Senior Design project, University of Cincinnati, Fall 2026 to Spring 2027, Applied Autonomy Lab @ UC Digital Futures.

## 2. Team and Advisors

| Member | Major | Main areas |
|---|---|---|
| Abhishek Chandra | Computer Science | Data, run recorder, features, scoring, model training |
| Taha Momayiz | Computer Engineering | Sensor node hardware and firmware, operator console |
| Muslim Khzir | Computer Science | Stream ingest, run controller, flight controller link |

Primary advisor: Prissha Chawla (PhD Candidate, CS). Secondary advisors: Dr. Manish Kumar, Luke Busse, Dr. Manuel Arias Chao, Dr. Chetan Kulkarni.

## 3. Documents

- [Project-Description.md](Project-Description.md): team, advisors, problem statement, and scope
- [User_Stories.md](User_Stories.md): stakeholders, user stories, use cases, acceptance criteria (Week 4)
- [Design_Diagrams/](Design_Diagrams/): system design
  - [D0_High_Level_Design.md](Design_Diagrams/D0_High_Level_Design.md): components, interfaces, data flow (Design D0)
  - [D1_Detailed_Design.md](Design_Diagrams/D1_Detailed_Design.md): data model, core algorithms, API contract (Design D1)
  - [D2_Detailed_Design.md](Design_Diagrams/D2_Detailed_Design.md): remaining components, edge cases, traceability (Design D2)
  - [Peer_Review_Notes.md](Design_Diagrams/Peer_Review_Notes.md): peer design review notes
- [Requirements_Document.md](Requirements_Document.md): requirements, priorities, constraints (v1.0)
- [Technical_Specification.md](Technical_Specification.md): architecture, interfaces, stack, traceability matrix (v1.0, traces to Requirements v1.0)
- [Tasklist.md](Tasklist.md): numbered task list with owners
- [Planning/](Planning/): milestones, timeline, effort matrix, work breakdown, risk register (Week 8 plan)
- [TP1A_analysis/](TP1A_analysis/): sensor position selection analysis (Test Plan 1A)
- [Presentation/](Presentation/): Fall Design Presentation deck (draft and final, PPTX and PDF), advisor feedback log, run sheet, phone speaker notes

## 4. Repository Layout

| Path | Contents |
|---|---|
| repository root | Project documents above; legacy replication scripts (`*_Paper_Replication.py`, `Final_*_Arizona.py`, `audio_features.py`, `round_data_loader.py`) |
| `Design_Diagrams/` | D0 to D2 documents, draw.io sources, PNG exports, PDFs |
| `Planning/` | Plan sources and figures |
| `Presentation/` | Fall Design Presentation deck, `Advisor_Feedback.md`, `Run_Sheet.md` |
| `TP1A_analysis/` | TP1A scripts and figures |
| `Test_Plan_Round_3/`, `scripts/` | Earlier test plan workbook and its generator |
| `bios/` | Professional biographies |

Raw recordings are kept on the lab OneDrive and the encrypted lab laptop, not in git.

## 5. Ethics, Licensing, and Responsible Use

- [Ethics_Statement.md](Ethics_Statement.md): privacy table for every data item, security self-audit and git history search, license table, attribution list, and AI-use disclosure (Week 11)
- [NOTICE](NOTICE): third-party libraries, datasets, adapted methods, and assets with their licenses
