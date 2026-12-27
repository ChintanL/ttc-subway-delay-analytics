"""Pure cleaning functions. No file or database access, so they are easy to test."""
import re

# canonical station -> (line, spellings seen in the raw data)
L1, L2, L3, L4 = "Line 1", "Line 2", "Line 3", "Line 4"
_STATIONS = {
    L1: """Finch|North York Centre=NORTH YORK CTR|York Mills|Lawrence|Eglinton|Davisville|St Clair|Summerhill|
Rosedale|Wellesley|College|Dundas|Queen|King|Union|St Andrew|Osgoode|St Patrick|Queen's Park=QUEENS PARK|Museum|
Dupont|St Clair West|Eglinton West|Glencairn|Lawrence West|Yorkdale|Wilson|Sheppard West|Downsview Park|Finch West|
York University=YORK UNIVERSITY STATIO|Pioneer Village=PIONEER VILLAGE STATIO|Highway 407|
Vaughan Metropolitan Centre=VAUGHAN MC=VMC""",
    L2: """Kipling|Islington|Royal York|Old Mill|Jane|Runnymede|High Park|Keele|Dundas West|Lansdowne|Dufferin|
Ossington|Christie|Bathurst|Bay|Sherbourne|Castle Frank|Broadview|Chester|Pape|Donlands|Greenwood|Coxwell|Woodbine|
Main Street|Victoria Park|Warden""",
    L3: """Lawrence East|Ellesmere|Midland|Scarborough Centre=SCARBOROUGH CTR=SCARB CTR|McCowan""",
    L4: """Bayview|Bessarion|Leslie|Don Mills""",
    "Interchange": """Bloor-Yonge=BLOOR=YONGE BD|Spadina=SPADINA BD=SPADINA YUS=SPADINA YU|
St George=ST GEORGE BD=ST GEORGE YUS=ST GEORGE YU|Sheppard-Yonge=SHEPPARD=YONGE SHP=YONGE SHEP|
Kennedy=KENNEDY BD=KENNEDY SRT""",
}
STATIONS, ALIASES = {}, {}
for _line, _txt in _STATIONS.items():
    for _entry in _txt.replace("\n", "").split("|"):
        _name, *_alts = _entry.split("=")
        STATIONS[_name] = _line
        for _a in [_name.upper(), *_alts]:
            ALIASES[_a] = _name

_BY_LENGTH = sorted(ALIASES, key=len, reverse=True)      # longest first: DUNDAS WEST before DUNDAS
_YARD = re.compile(r"\b(YARD|CARHOUSE|HOSTLER|WYE|BUILD UP)\b")
_LINEWIDE = re.compile(r"\b(LINE|LINES|SUBWAY|SUBWA|COMMIS|SCARBOROUGH RAPID)\b|YONGE.UNIV|BLOOR.{1,3}DAN|^YUS?/")
_BETWEEN = re.compile(r"\bTO\b|\bAND\b|/|&")


def clean_station(raw):
    """Return (location_name, location_type). Type is Station, Between stations, Yard, Line-wide or Unmapped."""
    s = re.sub(r"\s+", " ", str(raw).upper().replace(".", "")).strip()
    exact = re.sub(r" (STATION|STATIO|STATON|STN)$", "", s)
    if exact in ALIASES:
        return ALIASES[exact], "Station"
    if s in ALIASES:
        return ALIASES[s], "Station"
    if _YARD.search(s):
        return "Yard or carhouse", "Yard"
    if _LINEWIDE.search(s):
        return "Line-wide", "Line-wide"
    if _BETWEEN.search(s):
        return "Between stations", "Between stations"
    for a in _BY_LENGTH:
        if re.match(re.escape(a) + r" (STATION|STATIO|STATON|STN|CTR|PLATFORM|MIGRATIO)\b", s):
            return ALIASES[a], "Station"
    return "Unmapped", "Unmapped"


def clean_line(raw, station=None):
    """Map the 70 raw line codes to Line 1-4, Multiple or Unknown."""
    s = "" if raw is None or raw != raw else str(raw).upper().strip()
    hits = set()
    if not re.match(r"\d", s):                            # codes that start with a number are bus routes
        if re.search(r"YU|YONGE", s):
            hits.add(L1)
        if re.search(r"BD|B/D|DB|BLOOR|DANFORTH", s):
            hits.add(L2)
        if re.search(r"SRT|^RT$", s):
            hits.add(L3)
        if re.search(r"SHP|SHEP", s):
            hits.add(L4)
    if len(hits) == 1:
        return hits.pop()
    if hits:
        return "Multiple"
    home = STATIONS.get(station)                          # blank code: use the station if it is on one line only
    return home if home and home != "Interchange" else "Unknown"


GROUPS = {
    "Medical and injury": "MUI MUIR MUIRS MUIS MUPR1 PUMEL PUMST MRUI MRUIR MRPR1 PREL PRST",
    "Alarms, doors and cleanliness": "MUPAA MUD MUDD MUSAN MRPAA MRD MRDD MRSAN",
    "Fire and smoke": "MUFS MUPLA MUPLB MUPLC MRFS MRPLA MRPLB MRPLC",
    "Weather": "MUWEA MUFM MRWEA PUSIS PUTIS TUST TRST",
    "Operators and crew": "MUNOA MUESA MUNCA MUCSA MUCL MUIE MUWR MUTD MRNOA MRESA MRCL MRIE",
    "Signals, track and power": "MUATC MUPF",
    "Other": "MUSC PUMO",
}
_CODE_GROUP = {c: g for g, cs in GROUPS.items() for c in cs.split()}
_PREFIX_GROUP = {"E": "Train equipment", "P": "Signals, track and power",
                 "S": "Security and disorder", "T": "Operators and crew"}


def cause_group(code, known=True):
    """Group a TTC delay code into one of nine causes. The grouping is this project's, not the TTC's."""
    if not known:
        return "Other"
    return _CODE_GROUP.get(code) or _PREFIX_GROUP.get(code[:1], "Other")


def fix_text(s):
    """Repair the mis-encoded dashes and quotes in the City's code list."""
    s = re.sub(r"[^\x20-\x7e]+", "-", str(s))
    s = re.sub(r"\s+", " ", s).strip(" -").capitalize()
    for wrong, right in _WORDS:
        s = re.sub(wrong, right, s, flags=re.I)
    return s[:1].upper() + s[1:]


_WORDS = [(r"\bassualt\b", "assault"), (r"\bpaa\b", "passenger assistance alarm"),
          (r"\beas\b", "emergency alarm"), (r"\bopto\b", "one-person train operation"),
          (r"\batc\b", "automatic train control"), (r"\bttc\b", "TTC"), (r"\be\.?s\.?a\.?(?= |$)", "ESA"),
          (r"\bpostion\b", "position"), (r"\bt&s\b", "track and structure"), (r"\brc&s\b", "rail cars and shops")]
