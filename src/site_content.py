"""Content shown on the website: form questions and published dataset facts.

The numbers here are fixed facts about data/student-mat.csv and the committed
model. tests/test_site.py recomputes them so they cannot silently drift.
"""


def _options(*pairs):
    return [{"value": value, "label": label} for value, label in pairs]


def _choice(name, label, options, hint=""):
    return {"name": name, "label": label, "options": options, "hint": hint}


def _scale(name, label, low, high, hint=""):
    field = _choice(name, label, _options(*((str(n), str(n)) for n in range(1, 6))), hint)
    field.update(low=low, high=high)
    return field


YES_NO = _options(("yes", "Yes"), ("no", "No"))
EDUCATION = _options(
    ("0", "None"), ("1", "Primary (to 4th)"), ("2", "5th to 9th"),
    ("3", "Secondary"), ("4", "Higher"),
)
JOBS = _options(
    ("teacher", "Teacher"), ("health", "Health care"), ("services", "Civil services"),
    ("at_home", "At home"), ("other", "Other"),
)

FORM_STEPS = [
    {
        "short": "Student",
        "title": "About the student",
        "description": "School and personal details, as recorded in the dataset.",
        "fields": [
            _choice("school", "School", _options(("GP", "Gabriel Pereira"), ("MS", "Mousinho da Silveira")),
                    "The data comes from these two schools in Portugal."),
            _choice("sex", "Sex", _options(("F", "Female"), ("M", "Male"))),
            _choice("age", "Age", _options(*((str(n), str(n)) for n in range(15, 23)))),
            _choice("address", "Home area", _options(("U", "Urban"), ("R", "Rural"))),
        ],
    },
    {
        "short": "Family",
        "title": "Family background",
        "description": "Household details and the reason for choosing this school.",
        "fields": [
            _choice("famsize", "Family size", _options(("LE3", "3 or fewer"), ("GT3", "More than 3"))),
            _choice("Pstatus", "Parents live", _options(("T", "Together"), ("A", "Apart"))),
            _choice("Medu", "Mother's education", EDUCATION),
            _choice("Fedu", "Father's education", EDUCATION),
            _choice("Mjob", "Mother's job", JOBS),
            _choice("Fjob", "Father's job", JOBS),
            _choice("guardian", "Main guardian", _options(("mother", "Mother"), ("father", "Father"), ("other", "Other"))),
            _choice("reason", "Why this school", _options(
                ("home", "Close to home"), ("reputation", "Reputation"),
                ("course", "Course offered"), ("other", "Other"))),
            _scale("famrel", "Family relationships", "Very poor", "Excellent"),
        ],
    },
    {
        "short": "Study",
        "title": "Study habits",
        "description": "Time, attendance and past results.",
        "fields": [
            _choice("studytime", "Study time per week", _options(
                ("1", "Under 2 hours"), ("2", "2 to 5 hours"), ("3", "5 to 10 hours"), ("4", "Over 10 hours"))),
            _choice("traveltime", "Travel time to school", _options(
                ("1", "Under 15 min"), ("2", "15 to 30 min"), ("3", "30 to 60 min"), ("4", "Over 1 hour"))),
            _choice("failures", "Classes failed before", _options(("0", "None"), ("1", "1"), ("2", "2"), ("3", "3 or more"))),
            {"name": "absences", "label": "School absences", "number": True, "min": 0, "max": 93,
             "hint": "A whole number from 0 to 93."},
            _choice("higher", "Wants to go to university", YES_NO),
        ],
    },
    {
        "short": "Support and life",
        "title": "Support and daily life",
        "description": "The last questions. Ratings run from 1 to 5.",
        "fields": [
            _choice("schoolsup", "Extra support from school", YES_NO),
            _choice("famsup", "Study support from family", YES_NO),
            _choice("paid", "Paid extra maths classes", YES_NO),
            _choice("activities", "Extra-curricular activities", YES_NO),
            _choice("nursery", "Attended nursery school", YES_NO),
            _choice("internet", "Internet at home", YES_NO),
            _choice("romantic", "In a relationship", YES_NO),
            _scale("freetime", "Free time after school", "Very little", "A lot"),
            _scale("goout", "Going out with friends", "Rarely", "Very often"),
            _scale("Dalc", "Alcohol on school days", "Very low", "Very high"),
            _scale("Walc", "Alcohol on weekends", "Very low", "Very high"),
            _scale("health", "Health", "Very poor", "Very good"),
        ],
    },
]

# Count of students at each final maths grade (G3), 0 to 20.
GRADE_COUNTS = [38, 0, 0, 0, 1, 7, 15, 9, 32, 28, 56, 47, 31, 31, 27, 33, 16, 6, 12, 5, 1]

# Share of the Random Forest's impurity-based feature importance.
TOP_FACTORS = [
    ("School absences", 20.2),
    ("Classes failed before", 15.8),
    ("Health", 5.2),
    ("Mother's job", 5.1),
    ("Going out with friends", 4.4),
    ("Age", 3.5),
]
