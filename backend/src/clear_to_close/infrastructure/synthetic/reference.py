"""Reference data for the synthetic generator: fictional people, public place names."""

from __future__ import annotations

# (state code, state name, [(county, main city, typical recording backlog in days), ...])
STATES: tuple[tuple[str, str, tuple[tuple[str, str, int], ...]], ...] = (
    (
        "TX",
        "Texas",
        (
            ("Travis", "Austin", 6),
            ("Collin", "Plano", 3),
            ("Harris", "Houston", 5),
            ("Bexar", "San Antonio", 4),
        ),
    ),
    (
        "FL",
        "Florida",
        (("Hillsborough", "Tampa", 4), ("Orange", "Orlando", 3), ("Duval", "Jacksonville", 5)),
    ),
    ("NC", "North Carolina", (("Mecklenburg", "Charlotte", 3), ("Wake", "Raleigh", 2))),
    ("GA", "Georgia", (("Chatham", "Savannah", 5), ("Fulton", "Atlanta", 7))),
    ("AZ", "Arizona", (("Maricopa", "Mesa", 2), ("Pima", "Tucson", 3))),
    ("OH", "Ohio", (("Franklin", "Columbus", 4), ("Cuyahoga", "Cleveland", 6))),
    ("VA", "Virginia", (("Norfolk City", "Norfolk", 3), ("Fairfax", "Fairfax", 2))),
    ("ID", "Idaho", (("Ada", "Boise", 2),)),
    ("KY", "Kentucky", (("Fayette", "Lexington", 4),)),
    ("WI", "Wisconsin", (("Dane", "Madison", 3),)),
    ("NV", "Nevada", (("Washoe", "Reno", 4),)),
    ("UT", "Utah", (("Utah", "Provo", 2),)),
)

# Fictional processors (names generated for this project; any match to real people is chance).
PROCESSORS: tuple[tuple[str, str], ...] = (
    ("Dana Ortiz", "Closing A"),
    ("Priya Raman", "Closing A"),
    ("Marcus Bell", "Closing A"),
    ("Elena Varga", "Closing B"),
    ("Tomás Reyes", "Closing B"),
    ("Grace Liu", "Closing B"),
    ("Owen Fletcher", "Title Curative"),
    ("Hana Sato", "Title Curative"),
    ("Ruth Adeyemi", "Title Curative"),
    ("Leo Marchetti", "Closing C"),
    ("Nina Kowalski", "Closing C"),
    ("Sam Whitaker", "Closing C"),
)

STREET_NAMES: tuple[str, ...] = (
    "Juniper",
    "Calloway",
    "Bay Laurel",
    "Wren Hollow",
    "Marsh Pine",
    "Cedar",
    "Kestrel",
    "Old Mill",
    "Harbor View",
    "Quarry",
    "Linden",
    "Sumac",
    "Pelican Bay",
    "Aspen Ridge",
    "Willow Bend",
    "Copper Creek",
    "Larkspur",
    "Saddle Brook",
    "Maple Glen",
    "Stonegate",
    "Briar Patch",
    "Foxtail",
    "Heron Point",
    "Lantern Hill",
    "Meadowlark",
    "Redbud",
)
STREET_TYPES: tuple[str, ...] = (
    "Lane",
    "Court",
    "Drive",
    "Road",
    "Way",
    "Avenue",
    "Place",
    "Trail",
)

CONDITION_TYPES: tuple[tuple[str, str], ...] = (
    ("INCOME", "Updated pay stubs for the last 30 days"),
    ("ASSETS", "Explanation of large deposit"),
    ("APPRAISAL", "Appraisal review completed"),
    ("CREDIT", "Letter of explanation for credit inquiry"),
    ("INSURANCE", "Homeowners insurance binder"),
    ("EMPLOYMENT", "Verbal verification of employment"),
)

TITLE_REQUIREMENT_TEXT: tuple[str, ...] = (
    "Release of prior deed of trust",
    "Spousal joinder on the deed",
    "Survey or survey affidavit",
    "Satisfaction of HOA lien",
    "Proof of authority for signer",
    "Payoff of second-lien HELOC",
)
