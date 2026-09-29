# -*- coding: utf-8 -*-
"""
Generate the AeroSense Round 3 data-collection workbook.

Objective: detect propeller faults. Five final recording conditions (C1-C5),
three sessions (A, B, C), 87 planned recordings, 8 channels per recording.

Run from the repo root:
    python scripts/build_round3_plan.py

The Run_Log sheet is the label file for the dataset: every recorded file is
named <File_Prefix>_<CHANNEL>.wav, and File_Prefix/Run_ID is the join key.
"""
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_DIR, "Test_Plan_Round_3")
OUT = os.path.join(OUT_DIR, "AeroSense_Round3_Propeller_Test_Plan.xlsx")
os.makedirs(OUT_DIR, exist_ok=True)

FONT = "Arial"
MONO = "Consolas"
NAVY = "1F3864"
HDR_FILL = PatternFill("solid", fgColor=NAVY)
HDR_FONT = Font(name=FONT, color="FFFFFF", bold=True, size=10)
SUB_FILL = PatternFill("solid", fgColor="D9E2F3")
FILL_ME = PatternFill("solid", fgColor="FCE4D6")
GOOD_FILL = PatternFill("solid", fgColor="C6E0B4")
WARN_FILL = PatternFill("solid", fgColor="FFF2CC")
BAD_FILL = PatternFill("solid", fgColor="F8CBAD")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


# ------------------------------------------------------------------ helpers
def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def table(ws, start_row, headers, rows, fill_cols=(), wrap=True):
    """Write a styled header + body at start_row. Returns the last row written."""
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=start_row, column=j, value=h)
        c.fill, c.font, c.border = HDR_FILL, HDR_FONT, BORDER
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[start_row].height = 32
    for i, r in enumerate(rows, start=start_row + 1):
        for j, v in enumerate(r, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.border = BORDER
            c.alignment = Alignment(vertical="top", wrap_text=wrap)
            if j in fill_cols:
                c.fill = FILL_ME
    return start_row + len(rows)


def title(ws, row, text, size=14, color=NAVY):
    c = ws.cell(row=row, column=1, value=text)
    c.font = Font(name=FONT, bold=True, size=size, color=color)


def merged_text(ws, row, text, first_col, last_col, height, mono=False, fill=None, bold=False):
    ws.merge_cells(start_row=row, start_column=first_col, end_row=row, end_column=last_col)
    c = ws.cell(row=row, column=first_col, value=text)
    c.font = Font(name=MONO if mono else FONT, size=9 if mono else 10, bold=bold)
    c.alignment = Alignment(vertical="top", wrap_text=True)
    if fill:
        c.fill = fill
    ws.row_dimensions[row].height = height


def apply_font_everywhere(wb):
    """Arial on every cell, keeping bold/size/colour; diagrams stay monospace."""
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                f = c.font
                if f.name == MONO:
                    continue
                c.font = Font(name=FONT, size=f.size or 10, bold=f.bold, italic=f.italic,
                              color=f.color)


# ================================================================== DATA
CONDITIONS = [
    dict(code="C1", name="Steady low speed", throttle="35%, held", length=30, motors=1,
         does="Only the Arm 1 motor spins. Hold 35% throttle for 30 s.",
         looking="At low speed the propeller moves little air, so it is quiet. That makes the once-per-spin shake from a propeller that is heavier on one side easy to see in ACC1, instead of being buried under air noise.",
         best="Uneven weight (chips, missing material)",
         sensor="ACC1",
         why="Cleanest view of weight problems. Also the LOW end of three speed points (C1, C2, C3). How a fault signal grows as speed goes up is itself a clue to what kind of fault it is, and you need at least three points to see the shape of that trend - two points always look like a straight line.",
         watch="The ESC (the board driving the motor) runs less smoothly at low speed and adds its own noise. During setup, do one unlogged C1 run with a healthy propeller. If ACC1 looks messy, raise C1 to 40-45% BEFORE Session A, write the new value in this row, and never change it after.",
         legacy="None", was="C01"),
    dict(code="C2", name="Steady mid speed", throttle="55%, held", length=30, motors=1,
         does="Only the Arm 1 motor spins. Hold 55% throttle for 30 s.",
         looking="The middle speed point, where both sensors pick up useful signal. C2 is also the single-motor twin of C5 (same speed): comparing C2 and C5 on the same propeller shows exactly how much the other three motors get in the way.",
         best="All fault types",
         sensor="ACC1 + MIC1/MIC2",
         why="Middle of the three speed points, and the twin of C5. That pair tells us whether single-motor data and four-motor data (including the old Round 1/2 files) can be used together.",
         watch="Nothing specific.",
         legacy="1 - Stable RPM, but the old recordings had all four motors spinning. C5 is the closer match.",
         was="C02"),
    dict(code="C3", name="Steady high speed", throttle="75%, held", length=30, motors=1,
         does="Only the Arm 1 motor spins. Hold 75% throttle for 30 s.",
         looking="At high speed, air noise dominates. The blades' sound is loudest, so damage that changes a blade's SHAPE (a bend, a chipped edge, a twisted blade) shows up most clearly in the microphones.",
         best="Shape damage (bends, edge chips, blade angle)",
         sensor="MIC1/MIC2",
         why="Best view of shape damage, and the closest to real hover. The HIGH end of the three speed points.",
         watch="The loudest condition, so this is where mic gain gets set (see Sensor_Setup, step 6). Check the mics never clip - that is, never hit their maximum level.",
         legacy="None", was="C03"),
    dict(code="C4", name="Slow speed sweep", throttle="20% -> 85%, smooth", length=30, motors=1,
         does="Only the Arm 1 motor spins. Increase throttle smoothly from 20% to 85% over 30 s - no pauses, no jumps.",
         looking="Two things at once. (1) As speed rises, every sound the propeller makes rises in pitch with it, while room and frame sounds stay at a fixed pitch. On a spectrogram, propeller sounds draw DIAGONAL lines and background draws FLAT lines, so they can be told apart. (2) Partway through, the propeller passes the speed at which the arm wobbles most easily. A propeller that is heavier on one side makes ACC1 show a sharp spike at that moment - the bigger the spike, the worse the imbalance.",
         best="Telling fault TYPE apart; how bad uneven weight is",
         sensor="ACC1 + MIC1/MIC2 equally",
         why="The only condition showing how every signal changes across the whole speed range in one recording. Both sensors seeing the full range is what separates weight problems from shape problems.",
         watch="The sweep must be smooth and identical every time - use programmed throttle, not a hand on a stick. If the ACC1 spike is weak even with PB3, the sweep may be too fast: try a slower one during setup, then fix the length before Session A.",
         legacy="2 - Low to High RPM (old recordings had all four motors spinning)", was="C04"),
    dict(code="C5", name="All four motors", throttle="55%, held, all 4 motors", length=30, motors=4,
         does="All four motors spin, each with its own propeller. Arms 2-4 ALWAYS have healthy propellers. Hold 55% throttle on all four for 30 s.",
         looking="Does the fault still show up when three other motors are running? That is the realistic pre-flight situation, and it is how the old Round 1/2 data was recorded. Each accelerometer mostly feels its own arm, so ACC1-ACC4 together show WHICH arm has the problem. MIC3/MIC4 overhead hear roughly what a single microphone on a real test station would hear.",
         best="All fault types, with realistic interference",
         sensor="ACC1-ACC4 + MIC3/MIC4",
         why="Realism, plus the bridge to the ~477 old recordings (same number of motors running). If the fault is still detectable here, old and new data may be usable together, and a real pre-flight check could test all four arms at once.",
         watch="Neighbour propellers must be healthy and checked, or the other arms add their own fault signals. A mic placed near one motor still hears the other three loudly - mics can hint at which arm by loudness, but the accelerometers separate arms far more cleanly.",
         legacy="1 - Stable RPM. Closest true match: all four motors spinning, mic aimed at the test motor (= MIC1/MIC2 here).",
         was="C10"),
]
COND = {c["code"]: c for c in CONDITIONS}

# label columns derived from the propeller ID
PROP_LABELS = {
    "PR1": ("Healthy", 0), "PR2": ("Healthy", 0), "PR3": ("Healthy", 0),
    "PB1": ("Faulty", 1), "PB2": ("Faulty", 3), "PB3": ("Faulty", 3),
    "PD0": ("Healthy", 0), "PD1": ("Faulty", 1), "PD2": ("Faulty", 2),
    "PD3": ("Faulty", 3), "PD4": ("Faulty", 4),
}

# Healthy and faulty props alternate so battery drain / warm-up hit both equally.
# Session B uses a different motor, seat angle and prop order.
SESSION_PLAN = [
    ("A", "MH2", 0, ["PR1", "PB1", "PR2", "PB2", "PR3", "PB3"]),
    ("B", "MH3", 120, ["PB2", "PR3", "PB3", "PR1", "PB1", "PR2"]),
]

# Run_Log columns: (header, width, is_fill_in, explanation, example value)
RUN_COLS = [
    ("Run_ID", 10, False, "Unique ID for this recording. Never reuse or change it.", "R3-0007"),
    ("Session", 8, False, "A, B or C. What each session is: see Session_Log.", "A"),
    ("Order", 7, False, "Record this session's rows in this order. Healthy and faulty propellers are deliberately alternated.", 7),
    ("Condition", 9, False, "C1-C5: what the motor does. Details on the Conditions tab.", "C2"),
    ("Condition_Name", 20, False, "Plain name of the condition.", "Steady mid speed"),
    ("Test_Motor", 10, False, "The motor on Arm 1 (the arm being tested).", "MH2"),
    ("Propeller", 10, False, "The propeller on Arm 1. Look it up on the Equipment tab.", "PB1"),
    ("Healthy_or_Faulty", 11, False, "LABEL. What the model learns to predict.", "Faulty"),
    ("Damage_Level", 9, False, "LABEL. 0 = healthy, 4 = severe. PB levels are estimates; PD levels are controlled.", 1),
    ("Seat_Angle_deg", 9, False, "Rotational position the propeller was fitted at. Changes between sessions so the model does not memorise one mounting.", 0),
    ("Throttle", 18, False, "Throttle setting for this condition.", "55%, held"),
    ("Length_s", 8, False, "How long the condition runs, not counting the 2 s before and after the taps.", 30),
    ("Motors_Spinning", 9, False, "1 = only Arm 1. 4 = all four (C5 only).", 1),
    ("File_Prefix", 11, False, "Name every file from this recording <File_Prefix>_<CHANNEL>.wav.", "R3-0007"),
    ("Battery_V", 9, True, "FILL IN. Battery voltage just before the run.", 15.9),
    ("RPM_Measured", 10, True, "FILL IN. Actual speed during the run, from ESC telemetry. If not available live, leave blank and fill in later from the data.", 5120),
    ("All_8_Files_Saved", 10, True, "FILL IN. YES if MIC1-MIC4 and ACC1-ACC4 all saved with the right names.", "YES"),
    ("Sync_Taps_OK", 10, True, "FILL IN. YES if both taps show up in a mic file AND an accelerometer file. CHECK LATER if you cannot look during the session.", "CHECK LATER"),
    ("Status", 10, True, "FILL IN. PLANNED -> DONE. REDO if it must be recorded again; ABORTED if it will not be recorded (say why in Notes).", "DONE"),
    ("Notes", 38, True, "FILL IN. Anything unusual: a noise in the room, a wobble you saw, a redo and why.", "Door slammed at ~12 s; redone, second take clean."),
]
COL_IDX = {h: i + 1 for i, (h, *_rest) in enumerate(RUN_COLS)}
SESSION_COL = get_column_letter(COL_IDX["Session"])
STATUS_COL = get_column_letter(COL_IDX["Status"])


def build_runs():
    runs, n = [], 0

    def add(session, order, code, motor, prop, seat, note=""):
        nonlocal n
        n += 1
        c = COND[code]
        hof, dmg = PROP_LABELS[prop]
        rid = f"R3-{n:04d}"
        runs.append([rid, session, order, code, c["name"], motor, prop, hof, dmg, seat,
                     c["throttle"], c["length"], c["motors"], rid,
                     None, None, None, None, "PLANNED", note or None])

    for session, motor, seat, props in SESSION_PLAN:
        order = 0
        for prop in props:
            for code in ("C1", "C2", "C3", "C4", "C5"):
                order += 1
                add(session, order, code, motor, prop, seat)

    # Session C: damage ladder on one propeller. Order is forced (damage only grows),
    # so a healthy reference run at the start and end detects any drift over the session.
    order = 1
    add("C", order, "C2", "MH2", "PR1", 0, "Reference check - start of session.")
    for stage in ("PD0", "PD1", "PD2", "PD3", "PD4"):
        for code in ("C1", "C2", "C3", "C4", "C5"):
            order += 1
            note = ""
            if code == "C1":
                note = ("Record ALL five PD0 rows before making any damage." if stage == "PD0"
                        else f"Before this row: make damage step {stage}, weigh the propeller, write Mass_g on Equipment.")
            add("C", order, code, "MH2", stage, 0, note)
    order += 1
    add("C", order, "C2", "MH2", "PR1", 0, "Reference check - end of session. Should match the start-of-session check.")
    return runs


RUNS = build_runs()
N_RUNS = len(RUNS)
COUNT = {s: sum(1 for r in RUNS if r[1] == s) for s in ("A", "B", "C")}

wb = Workbook()

# ================================================================ README
ws = wb.active
ws.title = "README"
set_widths(ws, [30, 96, 30])
r = 1
title(ws, r, "AeroSense - Round 3 Data Collection Workbook")
r += 1
ws.cell(row=r, column=1, value=f"Propeller fault detection  |  5 conditions  |  3 sessions  |  {N_RUNS} planned recordings  |  8 channels each").font = Font(name=FONT, italic=True, color="595959")
r += 2


def section(text, color=NAVY):
    global r
    c = ws.cell(row=r, column=1, value=text)
    c.font = Font(name=FONT, bold=True, size=11, color=color)
    r += 1


def line(key, text, fill=None, bold_key=True):
    global r
    a = ws.cell(row=r, column=1, value=key)
    b = ws.cell(row=r, column=2, value=text)
    a.font = Font(name=FONT, bold=bold_key)
    a.alignment = b.alignment = Alignment(vertical="top", wrap_text=True)
    if fill:
        b.fill = fill
    r += 1


section("WHAT THIS WORKBOOK IS")
line("", "This workbook is both the PLAN and the LOGBOOK for Round 3. It lists every recording we will make, in order, with the exact setup - and it is where we write down what actually happened during each one. Later, the data-loading code reads the Run_Log tab to find out what each audio and vibration file contains (which propeller, healthy or faulty, which condition). In machine-learning terms, Run_Log is the label file for the whole dataset.")
line("Goal", "Record propeller sound (microphones) and vibration (accelerometers) under 5 conditions, using healthy and damaged propellers, so a model can learn to (1) tell a healthy propeller from a faulty one, (2) tell what kind of damage it is, and (3) tell how bad it is.")
r += 1

section("WHAT GETS RECORDED")
line("Every recording", "8 channels at once: 4 microphones (MIC1-MIC4) and 4 accelerometers (ACC1-ACC4). Each session also starts with four quick calibration recordings (S1-S4) on the Session_Log tab.")
line(f"Session A  ({COUNT['A']} rows)", "6 propellers (3 healthy, 3 faulty) x 5 conditions. Test motor MH2.")
line(f"Session B  ({COUNT['B']} rows)", "The same 6 propellers x 5 conditions, but on a different motor (MH3), with the propellers fitted at a different angle and recorded in a different order. This teaches the model to ignore which motor and which mounting - it should only care about the propeller.")
line(f"Session C  ({COUNT['C']} rows)", "One propeller damaged a little more at each step, from PD0 (healthy) to PD4 (severe), with all 5 conditions at every step - plus a healthy reference recording at the start and end. This is how we measure severity.")
r += 1

section("PROGRESS  (updates automatically as Status is filled in on Run_Log)")
for s in ("A", "B", "C"):
    f = (f'="Done "&COUNTIFS(Run_Log!${SESSION_COL}:${SESSION_COL},"{s}",Run_Log!${STATUS_COL}:${STATUS_COL},"DONE")'
         f'&" of "&COUNTIF(Run_Log!${SESSION_COL}:${SESSION_COL},"{s}")'
         f'&"     |     Redo: "&COUNTIFS(Run_Log!${SESSION_COL}:${SESSION_COL},"{s}",Run_Log!${STATUS_COL}:${STATUS_COL},"REDO")'
         f'&"     |     Aborted: "&COUNTIFS(Run_Log!${SESSION_COL}:${SESSION_COL},"{s}",Run_Log!${STATUS_COL}:${STATUS_COL},"ABORTED")')
    line(f"Session {s}", f, fill=SUB_FILL)
total_f = (f'="Done "&COUNTIF(Run_Log!${STATUS_COL}:${STATUS_COL},"DONE")'
           f'&" of "&(COUNTIF(Run_Log!${SESSION_COL}:${SESSION_COL},"A")+COUNTIF(Run_Log!${SESSION_COL}:${SESSION_COL},"B")+COUNTIF(Run_Log!${SESSION_COL}:${SESSION_COL},"C"))')
line("All sessions", total_f, fill=SUB_FILL)
r += 1

section("THE TABS - WHAT EACH ONE IS FOR")
line("README", "This page. How the workbook works, the rules, and what every Run_Log column means.")
line("Conditions", "The 5 things we make the motor do during a recording (C1-C5): what the motor does, what we are looking for, and which sensor matters most. Read before the first session; keep it open while recording.")
line("Sensor_Setup", "Where every microphone and accelerometer goes, what each channel is called, and a setup checklist. Sensors stay in the SAME place for all five conditions. Use it while building the rig at the start of each session.")
line("Session_Log", "Filled in once per session. Top table: setup details (date, sensor models, measured distances, mic gain, which motor is where). Bottom table: the four calibration recordings (S1-S4) made before the main recordings.")
line("Run_Log", f"The main sheet. One row = one recording. All {N_RUNS} rows are already planned - work down the list and fill in the ORANGE cells as you go. This is the sheet the code will read.")
line("Equipment", "Every propeller and motor: its ID, what was done to it, and its weight. The Propeller column in Run_Log refers to IDs on this tab.")
line("Safety", "Read before the first session. This round deliberately spins damaged propellers.")
line("Glossary", "Every technical word used in this workbook, in plain language.")
r += 1

section("HOW A SESSION WORKS")
line("1. Before", "Read Safety. Build the rig following Sensor_Setup and work through its checklist. Fill in this session's column of the setup table on Session_Log.")
line("2. Calibration", "Record S1-S4 (Session_Log, bottom table). About 5 minutes.")
line("3. Main recordings", "On Run_Log, use the filter arrow on the Session column to show only this session, then record the rows in Order, following 'How to record one row' below.")
line("4. After", "Check every row for this session says DONE or ABORTED - no PLANNED or REDO left. Copy all files to the shared drive in a folder named after the session (e.g. Round3/Session_A). Check the Progress box above.")
r += 1

section("HOW TO RECORD ONE ROW OF THE RUN_LOG")
steps = [
    "Find the next PLANNED row (lowest Order number) for this session.",
    "Check the propeller on Arm 1 matches the Propeller column, is fitted at Seat_Angle_deg, and its nut is tight.",
    "Read the battery voltage and write it in Battery_V. If it is below 15.0 V, swap to a charged battery first.",
    "Start recording all 8 channels. Name the files with the row's File_Prefix: R3-0007_MIC1.wav ... R3-0007_ACC4.wav.",
    "Tap the frame once, firmly. Wait 2 seconds.",
    "Run the condition exactly as written on the Conditions tab.",
    "Wait 2 seconds. Tap the frame again. Stop recording.",
    "Check all 8 files saved with the right names, and fill in All_8_Files_Saved.",
    "Fill in RPM_Measured (from ESC telemetry if available; otherwise leave it blank and fill it in later from the data).",
    "If you can, check both taps appear in a mic file AND an accelerometer file, and fill in Sync_Taps_OK (or CHECK LATER).",
    "Set Status to DONE. If something went wrong, set REDO, write what happened in Notes, and redo it before moving on. Once redone, change it to DONE and keep the note.",
]
for i, s in enumerate(steps, start=1):
    line(f"Step {i}", s)
line("Battery threshold", "15.0 V is a suggested swap point for a 4S battery (3.75 V per cell, measured at rest). It is our assumption, not a manufacturer figure - confirm it with the hardware team.", fill=WARN_FILL, bold_key=False)
r += 1

section("THE RULES - AND WHY EACH ONE PROTECTS THE DATASET")
line("Run_ID is the key", "Every file name starts with the Run_ID, and that is the only link between a file and its labels. Never rename files by hand, and never rely on file order to work out what a file is.")
line("Nothing in the setup changes during the round", "Sensor positions, mic gain, recording rates and ESC settings stay fixed for all three sessions. If something changes between a healthy and a faulty recording, the model can learn that change instead of the fault. If a change is unavoidable (a sensor falls off), write it in the Session_Log notes.")
line("Follow the Order column", "Healthy and faulty propellers are deliberately alternated. If all healthy propellers were recorded first, battery level and motor temperature would differ between healthy and faulty recordings - and the model could learn 'full battery = healthy'.")
line("Log battery voltage and real RPM", "The same throttle % does not give the same speed: the battery sags as it drains, and a damaged propeller drags differently. Logging both lets us check and correct for this later.")
line("Never delete a row", "Use REDO or ABORTED with a note. A missing row with no explanation looks like lost data.")
line("Two taps on every recording", "The taps line up the microphone and accelerometer files in time. Without them, any comparison between the two sensors is unreliable.")
r += 1

section("COLOUR KEY - WHICH CELLS YOU EDIT")
ck = ws.cell(row=r, column=1, value="Orange cell")
ck.fill = FILL_ME
line("Orange cell", "Fill this in during the session. These are the ONLY cells you should edit on Run_Log and Session_Log.")
ws.cell(row=r - 1, column=1).fill = FILL_ME
ws.cell(row=r, column=1).fill = HDR_FILL
line("Dark blue header", "Column title. On Run_Log, hover over a title to see what the column means.")
ws.cell(row=r - 1, column=1).font = Font(name=FONT, bold=True, color="FFFFFF")
line("Status: DONE", "Turns green automatically.")
ws.cell(row=r - 1, column=1).fill = GOOD_FILL
line("Status: REDO", "Turns yellow automatically.")
ws.cell(row=r - 1, column=1).fill = WARN_FILL
line("Status: ABORTED", "Turns red automatically.")
ws.cell(row=r - 1, column=1).fill = BAD_FILL
r += 1

section("RUN_LOG COLUMNS - WHAT EACH MEANS, WITH AN EXAMPLE OF A FILLED-IN ROW")
last = table(ws, r, ["Column", "What it means", "Example (filled-in row)"],
             [[h, expl, ex] for h, _w, _f, expl, ex in RUN_COLS])
for i, (h, _w, is_fill, _e, _x) in enumerate(RUN_COLS, start=r + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    if is_fill:
        ws.cell(row=i, column=3).fill = FILL_ME
r = last + 1
line("Which columns are the labels?", "Healthy_or_Faulty and Damage_Level are what the model learns to predict. The kind of damage each propeller has (uneven weight / shape / both) is on the Equipment tab - join on the Propeller column.")
ws.freeze_panes = "A4"

# ============================================================ CONDITIONS
ws = wb.create_sheet("Conditions")
headers = ["Code", "Name", "What the motor does", "Length (s)", "Motors spinning",
           "What we are looking for", "Best at catching", "Main sensor(s)",
           "Why it is in the final five", "Watch out for", "Closest Round 1/2 condition",
           "Old code (10-list)"]
rows = [[c["code"], c["name"], c["does"], c["length"], c["motors"], c["looking"], c["best"],
         c["sensor"], c["why"], c["watch"], c["legacy"], c["was"]] for c in CONDITIONS]
last = table(ws, 1, headers, rows)
set_widths(ws, [6, 18, 30, 8, 9, 54, 22, 16, 46, 46, 28, 9])
for i in range(2, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True, size=11)
    ws.cell(row=i, column=4).alignment = Alignment(horizontal="center", vertical="top")
    ws.cell(row=i, column=5).alignment = Alignment(horizontal="center", vertical="top")
ws.freeze_panes = "C2"
r = last + 2
merged_text(ws, r, "EVERY RECORDING, EVERY CONDITION:  start recording -> tap the frame -> wait 2 s -> run the condition -> wait 2 s -> tap again -> stop.", 1, 12, 20, bold=True, fill=SUB_FILL)
r += 1
merged_text(ws, r, "Throttle values (35 / 55 / 75 %, and the 20 -> 85 % sweep) are the team's chosen starting points, not measured speeds. Throttle % is only a command; the actual RPM depends on the battery and the propeller. S4 on Session_Log measures what RPM these settings really give, and RPM_Measured is logged on every row.", 1, 12, 32, fill=WARN_FILL)
r += 1
merged_text(ws, r, "Durations are 30 s so each recording can be cut into several 8-second windows - the same window length the Round 1/2 model uses - giving more training examples per recording.", 1, 12, 20)

# ========================================================== SENSOR SETUP
ws = wb.create_sheet("Sensor_Setup")
set_widths(ws, [12, 20, 34, 34, 32, 32, 40])
title(ws, 1, "Where the sensors go")
merged_text(ws, 2, "The sensors are in the SAME place for all five conditions - nothing moves between C1 and C5. If sensor positions changed from condition to condition, the model could learn the position change instead of the fault. What changes per condition is which sensor you pay most attention to (table further down).", 1, 7, 32, fill=SUB_FILL)

r = 4
ws.cell(row=r, column=1, value="1. CHANNELS").font = Font(name=FONT, bold=True, size=11, color=NAVY)
r += 1
chan_rows = [
    ["ACC1", "Accelerometer", "On top of Arm 1, within 2 cm of the motor's base.",
     "3-axis sensor: record all three and write down which way X points. 1-axis sensor: point it sideways, horizontally across the arm.",
     "Glue (epoxy or superglue) or a screw mount. NOT tape, Blu-Tack or magnets - they blur the faster vibrations.",
     "The most important vibration channel. Never on the motor itself - its outer shell spins."],
    ["ACC2", "Accelerometer", "Same spot on Arm 2 (same distance from its motor).", "Same as ACC1.", "Same as ACC1.",
     "Matters most in C5 (which arm?). In C1-C4 it shows how much shake leaks across the frame."],
    ["ACC3", "Accelerometer", "Same spot on Arm 3.", "Same as ACC1.", "Same as ACC1.", "As ACC2."],
    ["ACC4", "Accelerometer", "Same spot on Arm 4.", "Same as ACC1.", "Same as ACC1.", "As ACC2."],
    ["MIC1", "Microphone, type A", "On a floor stand, 30 cm out from the Arm 1 motor shaft, 10 cm above the propeller.",
     "Pointing at the Arm 1 motor hub.", "Foam windscreen on. The stand must NOT touch the bench or the drone.",
     "Main microphone. Side by side with MIC2 so the two mic types can be compared at the same spot."],
    ["MIC2", "Microphone, type B", "Right beside MIC1, capsules 2-3 cm apart.", "Same as MIC1.", "Same as MIC1.",
     "Answers 'which mic type works better near the propeller?'"],
    ["MIC3", "Microphone, type A", "50 cm straight above the centre of the drone, on a boom stand.",
     "Pointing straight down.", "Foam windscreen on. Stand on the floor, not touching the bench.",
     "Roughly what one mic on a real test station would hear. Hears all four motors about equally in C5."],
    ["MIC4", "Microphone, type B", "Right beside MIC3.", "Same as MIC3.", "Same as MIC3.",
     "Answers 'which mic type works better from a distance?'"],
]
last = table(ws, r, ["Channel", "Sensor", "Where it goes", "Which way it points", "How to attach", "Why / notes"], chan_rows)
for i in range(r + 1, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
r = last + 1
merged_text(ws, r, "The distances (2 cm, 30 cm, 10 cm, 50 cm) are recommended starting points, not values from a standard: close enough for a strong signal, outside the propeller guard and out of the downwash. Worth confirming with Dr. Kumar. What matters most is that they are measured, written in Session_Log, marked with floor tape, and never changed.", 1, 7, 34, fill=WARN_FILL)
r += 1
merged_text(ws, r, "Fewer than 4 microphones? Keep MIC1 first, then MIC2, then MIC3. If the accelerometers are 3-axis, name the files ACC1_X, ACC1_Y, ACC1_Z and so on.", 1, 7, 20)

r += 2
ws.cell(row=r, column=1, value="2. LAYOUT").font = Font(name=FONT, bold=True, size=11, color=NAVY)
r += 1
top_view = (
    "TOP VIEW  (looking down on the drone)\n"
    "Arm numbers are OUR labels - put them on the frame with tape. They may not match the flight controller's motor numbers.\n"
    "\n"
    "      Arm 4                                  Arm 1   <- the motor under test ALWAYS goes here\n"
    "     (neighbour)\n"
    "        [ACC4]                          [ACC1]              ( MIC1 + MIC2 )\n"
    "            \\                          /                   floor stand, 30 cm out from the\n"
    "             \\                        /                    Arm 1 motor shaft, 10 cm above\n"
    "              +-------- BODY --------+                     the propeller, pointing at the hub\n"
    "             /    ( MIC3 + MIC4 )     \\\n"
    "            /     50 cm straight up,   \\\n"
    "        [ACC3]    pointing down       [ACC2]\n"
    "      Arm 3                                  Arm 2\n"
    "     (neighbour)                            (neighbour)\n"
    "\n"
    "  [ACCn] = accelerometer glued on top of arm n, within 2 cm of the motor base (NOT on the motor).\n"
    "  Neighbour motors only spin in C5, and always carry healthy propellers."
)
merged_text(ws, r, top_view, 1, 7, 250, mono=True)
r += 1
side_view = (
    "SIDE VIEW OF ARM 1\n"
    "\n"
    "                                                     MIC1 + MIC2\n"
    "                                                        (o)   <- 10 cm above the propeller\n"
    "   ==========propeller==========                         |\n"
    "              [motor]          |<------- 30 cm ------->|  |\n"
    "   =======[ACC1]=========arm=====                         |   stand stands on the FLOOR,\n"
    "              |||||                                       |   not on the bench\n"
    "              |||||   <- downwash: air blown downward.   ===\n"
    "                         Never put a microphone here - it records wind, not the propeller."
)
merged_text(ws, r, side_view, 1, 7, 150, mono=True)

r += 2
ws.cell(row=r, column=1, value="3. WHAT TO WATCH IN EACH CONDITION  (same positions, different focus)").font = Font(name=FONT, bold=True, size=11, color=NAVY)
r += 1
focus_rows = [
    ["C1", "Arm 1 only", "MAIN - the once-per-spin shake from uneven weight",
     "Recording. Should be quiet - it shows how much shake leaks across the frame.",
     "Secondary", "Background reference", "ACC1 looks clean with a healthy propeller. If messy, see the C1 note on Conditions."],
    ["C2", "Arm 1 only", "MAIN", "Recording (leak check)", "MAIN", "Secondary", "Both sensor types look clean."],
    ["C3", "Arm 1 only", "Secondary", "Recording (leak check)", "MAIN - blade sound, shape damage",
     "Secondary", "Mics are not clipping. In Session A setup, this is where mic gain gets set."],
    ["C4", "Arm 1 only", "MAIN - look for the spike partway through", "Recording (leak check)",
     "MAIN - diagonal lines on the spectrogram", "Secondary", "The sweep was smooth, with no pauses or jumps."],
    ["C5", "All four", "MAIN", "MAIN - which arm has the problem",
     "Closest match to the old Round 1/2 recordings", "MAIN - what a real test-station mic would hear",
     "All four propeller nuts checked; neighbours have healthy propellers."],
]
last = table(ws, r, ["Condition", "Motors spinning", "ACC1", "ACC2 - ACC4", "MIC1 + MIC2 (near)",
                     "MIC3 + MIC4 (overhead)", "Check before moving on"], focus_rows)
for i in range(r + 1, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    for j in range(3, 7):
        v = ws.cell(row=i, column=j).value or ""
        if v.startswith("MAIN"):
            ws.cell(row=i, column=j).fill = GOOD_FILL

r = last + 2
ws.cell(row=r, column=1, value="4. SETUP CHECKLIST  (before the first recording of EVERY session)").font = Font(name=FONT, bold=True, size=11, color=NAVY)
r += 1
checklist = [
    ["1", "Arms labelled 1-4 with tape. Arm 1 = the motor under test. Write the mapping from our arm numbers to the flight controller's motor numbers in Session_Log."],
    ["2", "Accelerometers glued at their marked spots - the same spots every session. Cables taped to the arm every few cm so they cannot flap (a flapping cable creates fake vibration), and routed away from every propeller."],
    ["3", "Mic stands on their floor-tape marks, not touching the bench or the drone. Windscreens on."],
    ["4", "Measure the mic distances and write them in Session_Log."],
    ["5", "Channel check: tap each accelerometer, and tap near each mic, one at a time. Confirm each shows up on the RIGHT channel. Swapped channels are a silent dataset bug - ACC1 data saved as ACC3 would teach the model the wrong arm."],
    ["6", "Mic gain (Session A only): fit PR1, do one unlogged C3 run, and set gain so the loudest peaks reach about half of the recorder's meter - damaged propellers can be louder. Write the setting in Session_Log and use the SAME setting in Sessions B and C. Changing gain changes the scale of every loudness number, like changing units halfway through a dataset."],
    ["7", "ESC settings: save a copy (export or screenshot) before Session A. Do not change them during the round."],
    ["8", "Recording rates: write the mic and accelerometer recording rates in Session_Log. Keep them the same in every session."],
]
last = table(ws, r, ["Step", "What to do", "", "", "", "", ""], [[a, b, None, None, None, None, None] for a, b in checklist])
for i in range(r, last + 1):
    ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=7)
    if i > r:
        ws.row_dimensions[i].height = 30 if len(ws.cell(row=i, column=2).value) < 170 else 44
        ws.cell(row=i, column=1).alignment = Alignment(horizontal="center", vertical="top")
ws.freeze_panes = "A2"

# =========================================================== SESSION LOG
ws = wb.create_sheet("Session_Log")
set_widths(ws, [34, 42, 24, 24, 24, 13, 10, 14, 34, 8, 30])
title(ws, 1, "Session setup  (one column per session - fill in the orange cells)")
setup_items = [
    ["Date", "", None, None, None],
    ["Operators", "Who to ask later about anything odd.", None, None, None],
    ["What this session is", "",
     "Main set 1: 6 propellers x 5 conditions", "Main set 2: same 6 propellers, different motor, seat angle and order",
     "Damage ladder: one propeller damaged step by step (PD0 -> PD4)"],
    ["Test motor on Arm 1", "", "MH2", "MH3", "MH2"],
    ["Neighbour motors on Arms 2 / 3 / 4", "They only spin in C5.", "MH3 / MH4 / MH5", "MH2 / MH4 / MH5", "MH3 / MH4 / MH5"],
    ["Neighbour propeller IDs on Arms 2 / 3 / 4", "Must be healthy spares from the PR stock. Write their IDs.", None, None, None],
    ["Propeller seat angle (deg)", "Changes between A and B so the model does not memorise one mounting.", 0, 120, 0],
    ["Our arm numbers -> flight controller motor numbers", "E.g. 'Arm1=M2, Arm2=M4, ...'", None, None, None],
    ["How the frame is held", "Clamped / soft mounts / other. Changes how vibration travels, so it must stay the same.", None, None, None],
    ["Room / location", "Room acoustics affect the mics.", None, None, None],
    ["Mic type A model", "", None, None, None],
    ["Mic type B model", "", None, None, None],
    ["Mic gain setting", "Set once in Session A (Sensor_Setup step 6). Must be identical in B and C.", None, None, None],
    ["Mic recording rate (samples/s)", "", None, None, None],
    ["Accelerometer model and axes (1 or 3)", "", None, None, None],
    ["Accelerometer recording rate (samples/s)", "A recording only captures vibrations up to HALF this rate.", None, None, None],
    ["Accelerometer attachment method", "Glue / screw. Not tape or magnets.", None, None, None],
    ["Mic and accelerometer recorded by the same device? (Y/N)", "If not, the two taps are how we line the files up in time.", None, None, None],
    ["MIC1/MIC2: distance from Arm 1 shaft (cm) / height above propeller (cm)", "Target 30 / 10.", None, None, None],
    ["MIC3/MIC4: height above drone centre (cm)", "Target 50.", None, None, None],
    ["If the old Round 1/2 mic position is known, write it here", "Matching it helps compare C5 with the old data.", None, None, None],
    ["ESC firmware + settings saved as (file name)", "", None, None, None],
    ["Battery IDs used", "", None, None, None],
    ["Notes - anything that changed or went wrong", "", None, None, None],
]
last = table(ws, 2, ["Item", "Why we record it", "Session A", "Session B", "Session C"], setup_items)
for i in range(3, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    for j in (3, 4, 5):
        c = ws.cell(row=i, column=j)
        if c.value is None:
            c.fill = FILL_ME

r = last + 3
title(ws, r, "Calibration recordings  (every session, before the main recordings)", size=12)
r += 1
cal_rows = []
for s, motor in (("A", "MH2"), ("B", "MH3"), ("C", "MH2")):
    cal_rows += [
        ["S1 - Background noise", "All motors OFF. Record all 8 channels for 30 s. Nobody talking.", s,
         "-", "-", "OFF", 30, f"R3-{s}-S1", "Anything you could hear (air con, traffic)", None, None],
        ["S2 - Tap test", "Motors OFF. Tap the Arm 1 motor mount firmly 5 times, ~2 s apart, with a small mallet or screwdriver handle. Repeat on Arms 2, 3, 4.", s,
         "-", "-", "OFF", 60, f"R3-{s}-S2", "Does the ringing look like last session's? (If not, something may be loose.)", None, None],
        ["S3 - No propeller, low", "Take the Arm 1 propeller off. Run the motor at 20% for 20 s.", s,
         motor, "NONE", "20%", 20, f"R3-{s}-S3L", "RPM:", None, None],
        ["S3 - No propeller, higher", "Same, at 35%. S3 NEVER goes above 35% - see Safety.", s,
         motor, "NONE", "35%", 20, f"R3-{s}-S3H", "RPM:", None, None],
        ["S4 - Throttle -> RPM, healthy", "Fit PR1. Step throttle 20 / 35 / 55 / 75 / 85 %, holding each ~5 s.", s,
         motor, "PR1", "20-85% steps", 30, f"R3-{s}-S4H", "RPM at 20 / 35 / 55 / 75 / 85 %:", None, None],
        ["S4 - Throttle -> RPM, faulty", "Same with PB1. Expect different RPMs from the healthy run - that difference is itself useful data.", s,
         motor, "PB1", "20-85% steps", 30, f"R3-{s}-S4F", "RPM at 20 / 35 / 55 / 75 / 85 %:", None, None],
    ]
last = table(ws, r, ["Record", "What to do", "Session", "Motor", "Propeller", "Throttle", "Length_s",
                     "File_Prefix", "Write down", "Done?", "Notes"], cal_rows, fill_cols=(9, 10, 11))
for i in range(r + 1, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
dv_done = DataValidation(type="list", formula1='"YES,NO"', allow_blank=True)
ws.add_data_validation(dv_done)
dv_done.add(f"J{r + 1}:J{last}")
r = last + 1
merged_text(ws, r, "Why these four: S1 = the room's noise level, so the model can be checked against pure background. S2 = checks nothing has come loose since last session. S3 = the motor's own sound with no propeller, so anything that appears only with a propeller on must come from the propeller. S4 = what RPM each throttle % really gives. S3 is capped at 35% because a motor with no propeller spins far faster at the same throttle.", 1, 11, 46, fill=SUB_FILL)
ws.freeze_panes = "B3"

# =============================================================== RUN LOG
ws = wb.create_sheet("Run_Log")
headers = [h for h, *_ in RUN_COLS]
fill_cols = tuple(i + 1 for i, (_h, _w, f, _e, _x) in enumerate(RUN_COLS) if f)
last = table(ws, 1, headers, RUNS, fill_cols=fill_cols, wrap=False)
set_widths(ws, [w for _h, w, *_ in RUN_COLS])
for j, (h, _w, _f, expl, _x) in enumerate(RUN_COLS, start=1):
    ws.cell(row=1, column=j).comment = Comment(expl, "AeroSense")
notes_col = COL_IDX["Notes"]
for i in range(2, last + 1):
    ws.cell(row=i, column=notes_col).alignment = Alignment(vertical="top", wrap_text=True)
    if ws.cell(row=i, column=COL_IDX["Session"]).value == "C":
        ws.cell(row=i, column=COL_IDX["Session"]).fill = SUB_FILL
    for key in ("Healthy_or_Faulty", "Damage_Level"):
        ws.cell(row=i, column=COL_IDX[key]).font = Font(name=FONT, bold=True)
ws.freeze_panes = "B2"
ws.auto_filter.ref = f"A1:{get_column_letter(len(RUN_COLS))}{last}"

status_rng = f"{STATUS_COL}2:{STATUS_COL}{last}"
dv_status = DataValidation(type="list", formula1='"PLANNED,DONE,REDO,ABORTED"', allow_blank=False)
dv_yesno = DataValidation(type="list", formula1='"YES,NO"', allow_blank=True)
dv_sync = DataValidation(type="list", formula1='"YES,NO,CHECK LATER"', allow_blank=True)
for dv in (dv_status, dv_yesno, dv_sync):
    ws.add_data_validation(dv)
dv_status.add(status_rng)
files_col = get_column_letter(COL_IDX["All_8_Files_Saved"])
sync_col = get_column_letter(COL_IDX["Sync_Taps_OK"])
dv_yesno.add(f"{files_col}2:{files_col}{last}")
dv_sync.add(f"{sync_col}2:{sync_col}{last}")
ws.conditional_formatting.add(status_rng, CellIsRule(operator="equal", formula=['"DONE"'], fill=GOOD_FILL))
ws.conditional_formatting.add(status_rng, CellIsRule(operator="equal", formula=['"REDO"'], fill=WARN_FILL))
ws.conditional_formatting.add(status_rng, CellIsRule(operator="equal", formula=['"ABORTED"'], fill=BAD_FILL))

# ============================================================= EQUIPMENT
ws = wb.create_sheet("Equipment")
set_widths(ws, [10, 12, 52, 20, 11, 10, 16, 16, 46])
title(ws, 1, "Propellers")
prop_rows = [
    ["PR1", "Healthy", "None. Taken from the existing healthy stock (PR). Mark the hub with a paint pen.", "None", 0, None, "In hand", "A, B, C (reference)", ""],
    ["PR2", "Healthy", "None. Existing healthy stock.", "None", 0, None, "In hand", "A, B", ""],
    ["PR3", "Healthy", "None. Existing healthy stock.", "None", 0, None, "In hand", "A, B", "Three healthy propellers, not one - otherwise 'healthy' just means 'that one propeller'."],
    ["PB1", "Faulty", "Chip filed in, copying a real-world failure (Round 1/2 part).", "Uneven weight", "1 (est.)", None, "In hand", "A, B", "The subtle fault. Also used for S4."],
    ["PB2", "Faulty", "Material removed AND blade angle changed (Round 1/2 part).", "Both", "3 (est.)", None, "In hand", "A, B", ""],
    ["PB3", "Faulty", "Bend at the leading edge, simulating a stone hit (Round 1/2 part).", "Shape damage", "3 (est.)", None, "In hand", "A, B", "The obvious fault."],
    ["PD0", "Healthy", "A fresh propeller from the PR stock, relabelled PD. Recorded BEFORE any damage.", "None", 0, None, "To make (Session C)", "C", "Every later PD step is compared against this - record all five PD0 rows first."],
    ["PD1", "Faulty", "Same propeller: file a 2 mm chip into the trailing edge of ONE blade, about 70% of the way out from the hub.", "Uneven weight", 1, None, "To make (Session C)", "C", "Weigh before and after."],
    ["PD2", "Faulty", "Enlarge the same chip to 5 mm.", "Uneven weight", 2, None, "To make (Session C)", "C", ""],
    ["PD3", "Faulty", "Remove 10 mm from the tip of the same blade.", "Uneven weight", 3, None, "To make (Session C)", "C", ""],
    ["PD4", "Faulty", "Bend the leading edge of the same blade about 15 degrees over its outer third.", "Both", 4, None, "To make (Session C)", "C", "Both sensor types should now react. That is the expected reading, not a failure."],
]
last = table(ws, 2, ["Prop_ID", "Healthy_or_Faulty", "What was done to it", "Expected fault type",
                     "Damage_Level (0-4)", "Mass_g", "Status", "Used in sessions", "Notes"],
             prop_rows, fill_cols=(6,))
for i in range(3, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    ws.cell(row=i, column=2).fill = GOOD_FILL if ws.cell(row=i, column=2).value == "Healthy" else WARN_FILL
r = last + 1
merged_text(ws, r, "Mass_g: weigh each propeller, ideally on a 0.001 g scale. The drop in mass from PD0 to PD3 turns 'damage level' into a real number (grams removed). "
                   "PB damage levels are estimates based on the Round 1/2 descriptions; PD levels are controlled. The PD chip sizes (2 / 5 / 10 mm, 15 degrees) are the team's proposed steps, not values from a standard. "
                   "'Expected fault type' is what the physics predicts - the data will confirm or correct it.", 1, 9, 46, fill=WARN_FILL)

r += 2
title(ws, r, "Motors", size=12)
motor_rows = [
    ["MH2", "Healthy", "Test motor in Sessions A and C.", "Already appears in Round 1/2 with both healthy and faulty propellers."],
    ["MH3", "Healthy", "Test motor in Session B; neighbour in A and C.", ""],
    ["MH4", "Healthy", "Neighbour (spins in C5) in every session.", ""],
    ["MH5", "Healthy", "Neighbour (spins in C5) in every session.", "Replaced MH1 during Round 2."],
    ["MH1", "DO NOT USE", "Not used.", "Overheated during Round 2 around file H265."],
]
last = table(ws, r + 1, ["Motor_ID", "Condition", "Role in Round 3", "Notes"], motor_rows)
for i in range(r + 2, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    if ws.cell(row=i, column=2).value == "DO NOT USE":
        ws.cell(row=i, column=2).fill = BAD_FILL
ws.freeze_panes = "A3"

# ================================================================ SAFETY
ws = wb.create_sheet("Safety")
set_widths(ws, [30, 110])
title(ws, 1, "Safety - read before the first session")
merged_text(ws, 2, "This round deliberately spins damaged propellers at up to 85% throttle. Containment and safe distances must be agreed with the advisor BEFORE Session A.", 1, 2, 30, fill=WARN_FILL, bold=True)
safety_rows = [
    ["Blades breaking off", "A damaged propeller can fail and throw pieces at high speed. Use a guard or cage around the test stand. Nobody stands level with a spinning propeller. The risk grows through Session C - PD3 and PD4 are the ones to worry about."],
    ["Damage getting worse during testing", "Inspect the propeller before and after every run in Session C and for PB2/PB3. Photograph it. If a crack appears that you did not make on purpose, stop: the propeller no longer matches its Equipment description, and later recordings would be mislabelled."],
    ["All four motors spinning (C5)", "Four propellers, four times the energy. Check all four propeller nuts before each C5 run and keep clear of every arm, not just Arm 1. Neighbour arms use healthy propellers only."],
    ["Motor with no propeller (S3)", "With no propeller to push against, a motor spins far faster at the same throttle. S3 never goes above 35%. Check the actual RPM before letting it run the full 20 s."],
    ["Loose propeller", "Check the propeller nut is tight before each propeller's set of five recordings. The C4 sweep and C5 put the most load on it."],
    ["Overheating", "Back-to-back runs heat the motor. Let it rest between propellers and check its temperature (touch test or IR thermometer). MH1 overheated in Round 2 and is not used."],
    ["Batteries (LiPo)", "Swap below 15.0 V (suggested - confirm with the hardware team). Charge in a fire-safe bag and never leave it unattended. Stop using any battery that is puffed or damaged."],
    ["Hearing", "Wear hearing protection during high-speed runs (C3, C4, C5) in an enclosed room."],
]
last = table(ws, 4, ["Hazard", "What to do"], safety_rows)
for i in range(5, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)

# ============================================================== GLOSSARY
ws = wb.create_sheet("Glossary")
set_widths(ws, [26, 32, 100])
gloss = [
    ["Once per spin", "1x (first order)", "Something that happens exactly once per rotation. A propeller that is heavier on one side tugs the arm once every turn. At 3000 RPM that is 50 tugs per second."],
    ["Blade pulses", "Blade-pass frequency (BPF)", "Each blade pushes air as it passes, so a 2-blade propeller makes two sound pulses per turn. On a healthy propeller the two pulses match; damage one blade and they stop matching, which adds a once-per-spin pattern to the sound."],
    ["Spectrogram", "Spectrogram", "A picture of a recording: time left to right, pitch bottom to top, loudness as colour. The standard way to look at these recordings, and a common input format for audio models."],
    ["Diagonal vs flat lines", "Order tracking", "In a C4 spectrogram, anything caused by the spinning propeller rises in pitch as speed rises (diagonal line). Room and frame noise stays at one pitch (flat line). That separates propeller from background without any model."],
    ["The arm's wobble speed", "Structural resonance / natural frequency", "Every structure has a rhythm it flexes at easily, like a swing pushed at just the right moment. Pushed at that rhythm, a small force makes a big wobble - often 10 to 50 times bigger."],
    ["Amplified spike", "Resonance crossing", "The sharp, brief jump in ACC1 as the C4 sweep passes the arm's wobble speed. Its height grows with how uneven the propeller's weight is."],
    ["Sweep", "Sweep / ramp", "Changing speed smoothly and continuously from one end of a range to the other, with no pauses (C4)."],
    ["Through the metal", "Structure-borne", "Vibration reaching a sensor through solid parts - shaft, motor mount, arm. What an accelerometer measures."],
    ["Through the air", "Air-borne", "Sound reaching a sensor through the air. What a microphone measures."],
    ["Uneven weight", "Mass imbalance", "The propeller's weight is not centred on its spin axis, usually because a chip removed material from one blade. Makes a real sideways tug that grows with the square of speed: double the speed, four times the tug."],
    ["Shape damage", "Aerodynamic / geometry damage", "A bend, a chipped edge or a twisted blade. Changes how the blade pushes air more than what it weighs, so it shows up more in the microphones."],
    ["Leading / trailing edge", "Leading / trailing edge", "The leading edge is the front edge of a blade - the one that cuts into the air first. The trailing edge is the back edge."],
    ["Downwash", "Downwash", "The column of air a propeller blows downward. A microphone in it records wind instead of the propeller, so mics never go below a propeller."],
    ["Throttle vs RPM", "-", "Throttle (%) is what we command; RPM (rotations per minute) is how fast the propeller actually turns. The same throttle gives a different RPM as the battery drains, or when a damaged propeller drags differently. That is why RPM is logged on every run."],
    ["ESC", "Electronic Speed Controller", "The small board between battery and motor that switches the motor's coils on and off in sequence to make it spin. '55% throttle' is an instruction to the ESC."],
    ["Coil switching", "Commutation", "The ESC's job of powering motor coils in sequence. It gets rougher at low speed, which is why C1 may be noisier than hoped."],
    ["Mic gain / clipping", "Gain / clipping", "Gain is the mic's volume setting. If a sound is louder than the recorder can store, the tops of the wave get cut flat ('clipping') and that information is lost for good. Set gain once so the loudest condition (C3) does not clip, then never change it."],
    ["Recording rate", "Sample rate", "How many measurements per second are stored. A recording can only capture vibrations up to HALF its rate."],
    ["Time alignment", "Synchronisation (sync)", "Making sure the same moment lines up in the mic files and the accelerometer files. The two taps at the start and end of each recording are how we check it."],
    ["Seat angle", "Clocking angle", "Which rotational position the propeller was fitted onto the motor in. Changing it between sessions stops the model memorising one particular mounting."],
]
last = table(ws, 1, ["Plain term used here", "Technical name", "What it actually means"], gloss)
for i in range(2, last + 1):
    ws.cell(row=i, column=1).font = Font(name=FONT, bold=True)
    ws.cell(row=i, column=2).font = Font(name=FONT, italic=True, color="595959")
ws.freeze_panes = "A2"

# ================================================================== SAVE
apply_font_everywhere(wb)
wb.calculation.fullCalcOnLoad = True  # openpyxl stores no cached results; make Excel compute on open
wb.save(OUT)
print("saved:", OUT)
print("sheets:", wb.sheetnames)
print("runs:", N_RUNS, COUNT)
