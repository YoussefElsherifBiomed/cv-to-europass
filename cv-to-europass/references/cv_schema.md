# Canonical CV JSON

Every script reads and writes this one format. Fill it from the applicant's CV, and leave out keys with
no data (an empty list and a missing key mean the same thing).

## Conventions

- **Dates:** `"YYYY"`, `"YYYY-MM"` or `"YYYY-MM-DD"`, exactly as precise as the CV is. Never invent a month.
  `"end": "present"` (or `null`) means ongoing. A one-off event has `start` only and no `end` key
  (otherwise the site shows it as "Current").
- **Countries:** ISO 3166-1 alpha-2, lowercase (`"eg"`, `"de"`).
- **Languages:** ISO 639 codes. 639-1 (`"fr"`) or 639-2 (`"fra"`/`"fre"`) both work, and the scripts convert
  to the 639-2/B codes the site needs.
- **Descriptions:** any entry may have `"bullets": [...]` (one string per bullet), `"text": "..."` (plain
  paragraphs, `\n` between them), or both. Copy the applicant's wording; do not embellish.

## Shape

```json
{
  "person": {
    "first_name": "Amina", "last_name": "Haddad",
    "email": "amina@example.org",
    "phone": "1012345678", "phone_country_dialing": "20", "country_code": "eg",
    "address": {"line": "12 Nile St", "postcode": "12618", "city": "Giza", "country_code": "eg"},
    "websites": ["https://orcid.org/0000-0000-0000-0000"],
    "linkedin": "https://www.linkedin.com/in/amina-haddad/",
    "birth_date": "1999-04-02"
  },
  "about": "Optional short profile paragraph.",
  "mother_tongues": ["ar"],
  "languages": [
    {"code": "en", "listening": "C1", "reading": "C1", "spoken_interaction": "C1",
     "spoken_production": "C1", "writing": "C1"},
    {"code": "fr", "level": "A2"}
  ],
  "work": [
    {"title": "Research Assistant", "employer": "Example Institute", "city": "Cairo", "country_code": "eg",
     "start": "2024-06", "end": "present", "bullets": ["Did X.", "Did Y."]}
  ],
  "education": [
    {"degree": "B.Sc. in Biotechnology", "organisation": "Example University", "city": "Giza",
     "country_code": "eg", "website": "www.example.edu", "eqf": "6", "start": "2019", "end": "2023",
     "grade": "GPA 3.4/4.0", "thesis": "Title of the thesis", "bullets": ["Relevant coursework: ..."]}
  ],
  "skills": ["Cell culture", "Python (intermediate)"],
  "publications": [
    {"title": "...", "year": "2025", "authors": "Haddad A, ...", "journal": "Journal", "volume": "19(1):121",
     "reference": "doi:10.xxxx/xxxx", "publisher": ""}
  ],
  "conferences": [{"title": "Summer School on X, Organiser", "start": "2023-08", "end": "2023-08",
                   "location": "Online", "bullets": ["..."]}],
  "honours": [{"title": "Travel fellowship", "issuer": "Example University", "date": "2026"}],
  "certifications": [{"title": "Course name", "issuer": "Provider", "date": "2026-03", "mode": "online",
                      "bullets": ["..."], "link": "https://..."}],
  "projects": [{"title": "...", "start": "2023", "end": "2024", "bullets": ["..."], "link": "https://..."}],
  "memberships": [{"title": "Member, Example Society", "location": "", "start": "2025", "end": "present"}],
  "volunteering": [{"title": "...", "start": "2022", "end": "2023", "bullets": ["..."]}],
  "social_political": [{"title": "...", "location": "...", "start": "2020", "end": "2021"}],
  "creative_works": [{"title": "...", "start": "2021", "bullets": ["..."]}],
  "recommendations": [{"name": "Dr Jane Doe", "role": "Supervisor", "email": "jane@example.org", "text": "..."}],
  "hobbies": [{"title": "Chess", "text": "..."}],
  "driving_licences": ["B"],
  "custom_sections": [
    {"title": "Service and outreach", "entries": [{"title": "Reviewer, ...", "start": "2026", "end": "present",
                                                    "bullets": ["..."]}]}
  ],
  "order": ["education", "work", "publications", "conferences", "honours", "Service and outreach",
            "languages", "skills"]
}
```

## Mapping notes

| CV content | Put it in | Why |
|---|---|---|
| Jobs, research or teaching positions, internships | `work` | Only section with employer + position |
| Degrees | `education`, with `eqf` (bachelor 6, master 7, doctorate 8; secondary school usually 4) | EQF is shown by the site |
| Summer/winter schools, workshops, symposia, conferences attended | `conferences` | Dates + location + description all import |
| Online courses with a certificate | `certifications` (`mode`: workBased, projectBased, presential, online, hybrid, blended, researchLabBased) | |
| Awards, scholarships, bursaries, fellowships | `honours` | |
| Society memberships | `memberships` | |
| Talks, reviewing, organising, outreach, anything else with several entries | `custom_sections` | The site keeps one `Others` block per entry; the generator does this |
| Language test scores (IELTS, TOEFL, DELF) | CEFR levels in `languages`, and the score itself as a skill tag or in `about` | Europass shows only CEFR |
| "Interests" lines | `hobbies` | |

Approximate CEFR from tests (state that it is approximate when telling the applicant):
IELTS 4.0-5.0 = B1, 5.5-6.5 = B2, 7.0-8.0 = C1, 8.5+ = C2. TOEFL iBT 42-71 = B1, 72-94 = B2, 95-113 = C1, 114+ = C2.
