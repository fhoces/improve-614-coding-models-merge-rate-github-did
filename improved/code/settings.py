"""Every choice of the build, with its place in the paper (arXiv 2611.23216 v1). See log/frozen.txt."""
from datetime import datetime, timezone, timedelta

def T(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)

# Collection (Table S2, "Source", "Model-line query", "Developer histories", "Windows")
API = "https://api.github.com/search/issues"
USER_AGENT = "census-project-reproduction"     # generic client name, no token, no key
SECONDS_BETWEEN_REQUESTS = 6.5                  # unauthenticated search limit is 10 a minute
PER_PAGE = 100
MAX_RESULTS_PER_QUERY = 1000
MIN_WINDOW = timedelta(minutes=30)
MODEL_QUERY = 'is:pr "Co-Authored-By: Claude {model}" in:body created:{window}'
HISTORY_QUERY = 'is:pr author:{login} "Co-Authored-By: Claude" in:body created:{window}'
HISTORY_WINDOW = ("2026-05-26 00:00", "2026-07-16 23:59")

WEDNESDAYS = ["2026-07-08", "2026-07-15", "2026-07-22", "2026-07-29", "2026-08-05", "2026-08-12", "2026-08-19"]
COLLECTIONS = {
    # name: (model, list of (start, end) in UTC, both ends inclusive to the minute)
    "A_fable_june": ("Fable 5", [("2026-06-01 00:00", "2026-06-30 23:59")]),
    "B_fable_wednesdays": ("Fable 5", [(d + " 00:00", d + " 23:59") for d in WEDNESDAYS]),
    "D_opus48": ("Opus 4.8", [("2026-05-26 00:00", "2026-07-15 23:59")]),
}
INITIAL_SPLIT = {"D_opus48": timedelta(hours=12)}   # start with half days, split further only when a window exceeds 1,000

# Model line (Table S2, "Model-line check"), applied to co-author lines only (switch 1)
MODEL_REGEX = r"co-authored-by:\s*claude\s+(opus|sonnet|haiku|fable|mythos)\s+(\d+(?:\.\d+)*)"
COAUTHOR_LINE_REGEX = r"co-authored-by:?\s*claude[^\r\n]*"

TREATED_MODEL = "fable 5"
CONTROL_MODEL = "opus 4.8"

# Switches (log/frozen.txt, choices 2 to 7)
DROP_TWO_MODEL_BODIES = True          # Table S2 exclusions
TREATED_REQUIRE_ONE_MODEL = True      # Table S5: main sample names a model
USER_TYPE_KEPT = "User"               # section 3.2: a user account, not a bot
CONTROL_WINDOW = (T("2026-05-26 00:00"), T("2026-07-16 00:00"))   # "any day from May 26 to July 15"

# Phases, half-open, UTC (Table S2 "Suspension phases", "Exclusions")
PHASES = [
    ("P0", T("2026-05-26 00:00"), T("2026-06-09 18:00")),
    ("P1", T("2026-06-09 18:00"), T("2026-06-12 21:00")),
    ("P2", T("2026-06-15 00:00"), T("2026-07-01 00:00")),
    ("P3", T("2026-07-02 00:00"), T("2026-07-16 00:00")),
]
REFERENCE_PHASE = "P2"

# Outcome (section 3.4)
MERGE_WINDOW_SECONDS = 7 * 24 * 3600

# Estimator (section 3.5, Table S2 "Models")
AP_TOLERANCE = 1e-10
AP_MAX_ITER = 100000
CLUSTER = "developer"
