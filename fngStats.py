import csv
from difflib import SequenceMatcher
from dataclasses import dataclass, field
from typing import Dict
from collections import defaultdict

###############
## CONSTANTS ##
###############
THRESHOLD = 0.85
FNGS_COL_INDEX = 3         
ATTENDANCE_COL_INDEX = 3   
SKIP_HEADERS = True        

########################
## Helper Function(s) ##
########################

def norm(s: str) -> str:
    # lowercase, trim, collapse internal whitespace
    return " ".join(s.strip().lower().split())

def similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


###############
## Class(es) ##
###############

@dataclass
class FNG:
    name: str
    fng_date: str
    first_ao: str
    last_post: str
    aos_visited: Dict[str, int] = field(default_factory=dict)
    num_posts: int = 1

    def visit(self, ao_name: str) -> None:
        """Increment visit count for a given AO."""
        self.aos_visited[ao_name] = self.aos_visited.get(ao_name, 0) + 1

    
#######################
## Main Script Logic ##
#######################

# -------- Step 1: Build FNGs from fngs.csv --------
FNGs = []

with open("fngs.csv", newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    if SKIP_HEADERS:
        next(reader, None)
    for row in reader:
        # split possible multiple names in the cell
        for s in row[3].split(","):

            if len(s) > 2 and s[0].isnumeric() and s[1] == " ": #remove fng count and space from line preceding name
                s = s[2:]
            if len(s) > 1 and s[0] == "@": # remove preceding @ if necessaary
                s = s[1:]
            if s in [0, "0", "none", "None"]:
                continue

            name = norm(s)
            if not name:
                continue
            fng = FNG(name=name,fng_date=row[1],first_ao=row[0],last_post=row[1])
            fng.visit(row[0]) 
            FNGs.append(fng)   

#for fng in FNGs:
#    print(fng)

#print(FNGs)

# -------- Step 2: Stream attendance.csv and update FNGs --------
with open("attendance.csv", newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    if SKIP_HEADERS:
        next(reader, None)
    for row in reader:
        if len(row) <= ATTENDANCE_COL_INDEX:
            continue
        candidate = norm(row[ATTENDANCE_COL_INDEX])

        # find the best fuzzy match among FNG keys
        best_key = None
        best_score = 0.0
        best_fng = None
        for fng in FNGs:
            score = similar(candidate, fng.name)
            if score >= THRESHOLD and score > best_score:
                best_key = fng.name
                best_fng = fng
                best_score = score

        # if a match is found, mark True and increment count
        if best_fng is not None:
            best_fng.num_posts += 1
            best_fng.last_post = row[1]
            best_fng.visit(row[0])

# ---- Step 3: Output data to CSV file ----
# sort list of FNGs for printing to file
FNGs.sort(key=lambda f: f.name) 

with open("fngs_summary.csv", "w", newline="", encoding="utf-8") as out:
    writer = csv.writer(out)
    # headers exactly as requested
    writer.writerow(["Name", "First Post", "Most Recent Post", "Posts", "First AO", "Most Visited AO"])
    for fng in FNGs:
        
        #Determine most visited AO
        most_visited = max(fng.aos_visited, key=fng.aos_visited.get) 

        writer.writerow([fng.name, fng.fng_date, fng.last_post, fng.num_posts, fng.first_ao, most_visited])

# -------------------------
# Additional analysis + output
# -------------------------

total_fngs = len(FNGs)
more_than_1 = sum(1 for f in FNGs if f.num_posts > 1)
more_than_2 = sum(1 for f in FNGs if f.num_posts > 2)
pct_more_than_1 = (more_than_1 / total_fngs * 100) if total_fngs else 0.0
pct_more_than_2 = (more_than_2 / total_fngs * 100) if total_fngs else 0.0

# Per-first-AO breakdown
ao_total = defaultdict(int)
ao_more1 = defaultdict(int)
for f in FNGs:
    ao_total[f.first_ao] += 1
    if f.num_posts > 1:
        ao_more1[f.first_ao] += 1

# Console output
print()
print("FNG Summary Stats")
print("-----------------")
print(f"Total FNGs: {total_fngs}")
print(f"FNGs with >1 post: {more_than_1} ({pct_more_than_1:.2f}%)")
print(f"FNGs with >2 posts: {more_than_2} ({pct_more_than_2:.2f}%)")
print()
print("By First AO (AO, total_fngs, fngs_with_>1_post, pct_with_>1):")
for ao in sorted(ao_total):
    tot = ao_total[ao]
    more1 = ao_more1.get(ao, 0)
    pct = (more1 / tot * 100) if tot else 0.0
    print(f"{ao}: {tot}, {more1}, {pct:.2f}%")

# Write analysis CSV
with open("fng_stats.csv", "w", newline="", encoding="utf-8") as sf:
    sw = csv.writer(sf)
    sw.writerow(["Metric", "Value"])
    sw.writerow(["Total FNGs", total_fngs])
    sw.writerow(["FNGs with >1 post", more_than_1])
    sw.writerow(["Pct >1 post", f"{pct_more_than_1:.2f}%"])
    sw.writerow(["FNGs with >2 posts", more_than_2])
    sw.writerow(["Pct >2 posts", f"{pct_more_than_2:.2f}%"])
    sw.writerow([])
    sw.writerow(["First AO", "Total FNGs", "FNGs >1 post", "Pct >1 post"])
    for ao in sorted(ao_total):
        tot = ao_total[ao]
        more1 = ao_more1.get(ao, 0)
        pct = (more1 / tot * 100) if tot else 0.0
        sw.writerow([ao, tot, more1, f"{pct:.2f}%"])
