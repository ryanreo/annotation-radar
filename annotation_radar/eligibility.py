from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Job


@dataclass
class KenyaVerdict:
    score: int
    label: str
    reason: str

    @property
    def eligible(self) -> bool:
        return self.score >= 65


COUNTRY_NAMES = {
    "ke": "Kenya",
    "za": "South Africa",
    "ng": "Nigeria",
    "gh": "Ghana",
    "ug": "Uganda",
    "tz": "Tanzania",
    "rw": "Rwanda",
    "et": "Ethiopia",
    "eg": "Egypt",
    "in": "India",
    "ph": "Philippines",
    "us": "United States",
    "gb": "United Kingdom",
    "ca": "Canada",
    "au": "Australia",
    "nz": "New Zealand",
    "de": "Germany",
    "fr": "France",
    "es": "Spain",
    "br": "Brazil",
    "mx": "Mexico",
    "ar": "Argentina",
    "co": "Colombia",
    "pk": "Pakistan",
    "bd": "Bangladesh",
    "id": "Indonesia",
    "my": "Malaysia",
    "sg": "Singapore",
    "jp": "Japan",
    "kr": "South Korea",
    "cn": "China",
    "tw": "Taiwan",
    "ua": "Ukraine",
    "pl": "Poland",
    "ro": "Romania",
    "tr": "Turkey",
    "ae": "United Arab Emirates",
    "sa": "Saudi Arabia",
    "il": "Israel",
    "bg": "Bulgaria",
    "cz": "Czechia",
    "dk": "Denmark",
    "fi": "Finland",
    "gr": "Greece",
    "hr": "Croatia",
    "hu": "Hungary",
    "ie": "Ireland",
    "it": "Italy",
    "lt": "Lithuania",
    "lv": "Latvia",
    "nl": "Netherlands",
    "no": "Norway",
    "pt": "Portugal",
    "se": "Sweden",
    "si": "Slovenia",
    "sk": "Slovakia",
    "ch": "Switzerland",
    "at": "Austria",
    "be": "Belgium",
    "ee": "Estonia",
    "lu": "Luxembourg",
}

AFRICAN_CODES = {"ke", "za", "ng", "gh", "ug", "tz", "rw", "et", "eg"}

COUNTRY_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(?:united states|u\.s\.a?|usa|us)\b", re.I), "us"),
    (re.compile(r"\b(?:united kingdom|u\.k\.|uk|great britain|britain)\b", re.I), "gb"),
    (re.compile(r"\bcanada\b", re.I), "ca"),
    (re.compile(r"\baustralia\b", re.I), "au"),
    (re.compile(r"\bnew zealand\b", re.I), "nz"),
    (re.compile(r"\bkenya\b", re.I), "ke"),
    (re.compile(r"\bsouth africa\b", re.I), "za"),
    (re.compile(r"\bnigeria\b", re.I), "ng"),
    (re.compile(r"\bghana\b", re.I), "gh"),
    (re.compile(r"\buganda\b", re.I), "ug"),
    (re.compile(r"\btanzania\b", re.I), "tz"),
    (re.compile(r"\brwanda\b", re.I), "rw"),
    (re.compile(r"\bethiopia\b", re.I), "et"),
    (re.compile(r"\begypt\b", re.I), "eg"),
    (re.compile(r"\bindia\b", re.I), "in"),
    (re.compile(r"\bphilippines\b", re.I), "ph"),
    (re.compile(r"\bgermany\b", re.I), "de"),
    (re.compile(r"\bfrance\b", re.I), "fr"),
    (re.compile(r"\bspain\b", re.I), "es"),
    (re.compile(r"\bbrazil\b", re.I), "br"),
    (re.compile(r"\bmexico\b", re.I), "mx"),
    (re.compile(r"\bargentina\b", re.I), "ar"),
    (re.compile(r"\bcolombia\b", re.I), "co"),
    (re.compile(r"\bpakistan\b", re.I), "pk"),
    (re.compile(r"\bbangladesh\b", re.I), "bd"),
    (re.compile(r"\bindonesia\b", re.I), "id"),
    (re.compile(r"\bmalaysia\b", re.I), "my"),
    (re.compile(r"\bsingapore\b", re.I), "sg"),
    (re.compile(r"\bjapan\b", re.I), "jp"),
    (re.compile(r"\bsouth korea\b", re.I), "kr"),
    (re.compile(r"\bchina\b", re.I), "cn"),
    (re.compile(r"\btaiwan\b", re.I), "tw"),
    (re.compile(r"\bukraine\b", re.I), "ua"),
    (re.compile(r"\bpoland\b", re.I), "pl"),
    (re.compile(r"\bromania\b", re.I), "ro"),
    (re.compile(r"\bturkey\b", re.I), "tr"),
    (re.compile(r"\bbulgaria\b", re.I), "bg"),
    (re.compile(r"\bnetherlands\b", re.I), "nl"),
    (re.compile(r"\bireland\b", re.I), "ie"),
    (re.compile(r"\bitaly\b", re.I), "it"),
    (re.compile(r"\bsweden\b", re.I), "se"),
    (re.compile(r"\bswitzerland\b", re.I), "ch"),
    (re.compile(r"\baustria\b", re.I), "at"),
    (re.compile(r"\bbelgium\b", re.I), "be"),
]

KENYA_EXCLUDED_RE = re.compile(
    r"(?:"
    r"\bnot available in kenya\b|\bexcluding kenya\b|"
    r"\bkenya is not (?:supported|eligible|available)\b|"
    r"\bnot (?:open|available) to (?:candidates?|applicants?|residents?) in kenya\b|"
    r"\bkenyan? (?:applicants?|candidates?) (?:are )?(?:not|ineligible)\b"
    r")",
    re.I,
)

RESTRICTED_PHRASES = [
    r"\b(?:us|u\.s\.|usa|united states)[- ](?:only|based)\b",
    r"\b(?:us|u\.s\.|usa|united states)\s+(?:only|residents?|citizens?)\b",
    r"\bmust (?:be )?(?:based|located|reside) in (?:the )?(?:us|usa|united states|uk|canada|australia|new zealand)\b",
    r"\bauthori[sz]ed to work in (?:the )?(?:us|usa|united states|uk|canada|australia|new zealand)\b",
    r"\b(?:uk|canada|australia|new zealand|philippines|india|nigeria|south africa|japan|bulgaria)[- ](?:only|based)\b",
    r"\b(?:uk|canada|australia|new zealand|philippines|india|nigeria|south africa|japan|bulgaria)\s+(?:only|residents?)\b",
    r"\bopen only to (?:us|uk|canadian|australian|new zealand)\b",
    r"\bremote (?:within|in) (?:the )?(?:us|usa|united states|uk|canada|australia|new zealand)\b",
    r"\blatam only\b",
    r"\beurope(?:an union)? only\b",
]

LOCATION_WORLDWIDE_RE = re.compile(
    r"\b(?:worldwide|world[- ]wide|anywhere|global(?:ly)?|work from anywhere)\b", re.I
)
# A description saying "a global network" or "our global team" does NOT mean
# the role is open worldwide. Require explicit work-eligibility language.
DESCRIPTION_WORLDWIDE_RE = re.compile(
    r"(?:"
    r"open (?:to|worldwide)|worldwide remote|remote worldwide|"
    r"work from anywhere|anywhere in the world|fully remote|100% remote|"
    r"remote[- ]first|remote (?:role|position|job)|work remotely|"
    r"remote work (?:is )?(?:available|allowed|ok)|telecommute"
    r")",
    re.I,
)
AFRICA_RE = re.compile(r"\b(?:africa|sub[- ]saharan)\b", re.I)
AFRICA_DESCRIPTION_RE = re.compile(
    r"(?:"
    r"open to africa|applicants? (?:in|from) africa|based in africa|"
    r"across africa|africa[- ]based|sub[- ]saharan africa|"
    r"african (?:applicants|countries|nationals)"
    r")",
    re.I,
)
EMEA_RE = re.compile(r"\b(?:emea|middle east and africa)\b", re.I)
REMOTE_RE = re.compile(r"\b(?:remote|work from home|wfh)\b", re.I)
DESCRIPTION_REMOTE_RE = re.compile(
    r"(?:"
    r"fully remote|100% remote|remote[- ]first|remote (?:role|position|job)|"
    r"work remotely|remote work|telecommute|wfh"
    r")",
    re.I,
)
WORK_MODE_REMOTE_RE = re.compile(r"\bremote\b", re.I)


def _country_label(codes: list[str]) -> str:
    return ", ".join(COUNTRY_NAMES.get(code, code.upper()) for code in codes)


def _codes_from_text(text: str) -> list[str]:
    found: list[str] = []
    for pattern, code in COUNTRY_PATTERNS:
        if pattern.search(text) and code not in found:
            found.append(code)
    return found


def _has_restriction(text: str) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in RESTRICTED_PHRASES)


def _text(job: Job) -> str:
    return " ".join(
        part
        for part in (
            job.title,
            job.location,
            job.work_mode,
            job.description,
            " ".join(job.countries),
            " ".join(job.regions),
            " ".join(job.tags),
        )
        if part
    ).lower()


def score_kenya(job: Job) -> Job:
    text = _text(job)
    location = (job.location or "").lower()
    description = (job.description or "").lower()
    codes = [str(code).lower() for code in job.countries if code]
    regions = [str(region).lower() for region in job.regions if region]
    location_codes = _codes_from_text(location)
    if not codes:
        codes = location_codes

    # 1. Explicit Kenya exclusions beat everything else.
    if KENYA_EXCLUDED_RE.search(text):
        verdict = KenyaVerdict(0, "Restricted", "The posting explicitly excludes Kenya.")
    # 2. A country restriction that does not include Kenya.
    elif _has_restriction(text) and "ke" not in codes:
        verdict = KenyaVerdict(0, "Restricted", "The posting contains an explicit country restriction.")
    # 3. Explicit Kenya mention.
    elif "ke" in codes or "kenya" in location or re.search(r"\bkenya\b", text):
        verdict = KenyaVerdict(
            100,
            "Kenya eligible",
            "Kenya is explicitly named in the posting or eligibility data.",
        )
    # 4. A country list without Kenya is a restriction, even if the
    #    description contains generic "worldwide" marketing language.
    elif codes and "ke" not in codes:
        african = [code for code in codes if code in AFRICAN_CODES]
        if african:
            verdict = KenyaVerdict(
                35,
                "Other African country",
                f"Lists {_country_label(african)} but not Kenya; treat as location-restricted until confirmed.",
            )
        else:
            verdict = KenyaVerdict(
                12,
                "Country-restricted",
                f"Lists countries but not Kenya: {_country_label(codes)}.",
            )
    # 5. Region metadata.
    elif "africa" in regions:
        verdict = KenyaVerdict(82, "Africa eligible", "The posting is tagged for Africa.")
    # 6. Location-specific signals.
    elif LOCATION_WORLDWIDE_RE.search(location):
        verdict = KenyaVerdict(85, "Worldwide", "The location is worldwide / work-from-anywhere.")
    elif AFRICA_RE.search(location):
        verdict = KenyaVerdict(82, "Africa eligible", "The location mentions Africa.")
    elif EMEA_RE.search(location):
        verdict = KenyaVerdict(74, "Africa / EMEA", "The location covers EMEA, which includes Kenya.")
    elif _has_restriction(location):
        verdict = KenyaVerdict(8, "Country-restricted", "The location contains a country restriction.")
    # 7. Description-level signals. Be strict: "a global network" is not an
    #    eligibility statement, but "fully remote" or "open worldwide" is.
    elif _has_restriction(description):
        verdict = KenyaVerdict(8, "Country-restricted", "The description contains a country restriction.")
    elif DESCRIPTION_WORLDWIDE_RE.search(description):
        verdict = KenyaVerdict(85, "Worldwide", "The description explicitly says worldwide / work-from-anywhere.")
    elif AFRICA_DESCRIPTION_RE.search(description):
        verdict = KenyaVerdict(82, "Africa eligible", "The description explicitly mentions African eligibility.")
    elif EMEA_RE.search(description):
        verdict = KenyaVerdict(74, "Africa / EMEA", "The description covers EMEA, which includes Kenya.")
    elif DESCRIPTION_REMOTE_RE.search(description):
        verdict = KenyaVerdict(62, "Remote — verify", "Remote role, but no country or region is stated.")
    # 8. Generic remote is the weakest positive signal, so it comes last.
    elif REMOTE_RE.search(location):
        verdict = KenyaVerdict(62, "Remote — verify", "Remote role, but no country or region is stated.")
    elif WORK_MODE_REMOTE_RE.search(job.work_mode or ""):
        verdict = KenyaVerdict(62, "Remote — verify", "Marked remote, but no country or region is stated.")
    else:
        verdict = KenyaVerdict(42, "Unclear", "No location or remote-eligibility information found.")

    job.kenya_score = verdict.score
    job.kenya_label = verdict.label
    job.kenya_reason = verdict.reason
    return job
