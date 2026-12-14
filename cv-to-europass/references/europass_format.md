# Europass reference material (collected Dec 2026)

Everything here was learned from real exports of the Europass CV editor (europa.eu/europass), Dec 2026.
Each site PDF carries its data as an embedded XML file named attachment.xml.

## Data format

- Root `<Candidate>`, default namespace `http://www.europass.eu/1.0`, plus the `hr`, `oa`, `eures` and `xsi` namespaces.
- The old v3 `SkillsPassport` XML is rejected by the site ("old format of the Europass documents").
- The upload accepts Europass XML on its own, or a PDF with the XML embedded. The limit is 20 MB.
- `scripts/build_xml.py` writes this format. `scripts/xml_to_json.py` reads it back, from XML or from a Europass PDF.

## Editor section → XML element

| Editor section | XML element |
|---|---|
| Work experience | `EmploymentHistory/EmployerHistory/PositionHistory` (bullets in `oa:Description`, Quill HTML, escaped) |
| Education and training | `EducationHistory/EducationOrganizationAttendance` |
| Language skills | Mother tongue is `CandidatePerson/PrimaryLanguageCode` (ISO 639-3, e.g. `ara`). Other languages are `PersonQualifications/PersonCompetency` with CEF dimension codes |
| Honours and awards | `Certifications/Certification` (not CourseCertifications) |
| Publications | `PublicationHistory/Publication` |
| Conferences and seminars | `ConferencesAndSeminars/ConferenceAndSeminar` (Title, Date, Location) |
| Networks and memberships | `NetworksAndMemberships/NetworkAndMembership/Activity` |
| Skills | `Skills/PersonCompetency` with `hr:TaxonomyID` `Digital_Skill` |
| Custom section | `Others` (Title + Other), plus `<Custom>true</Custom>` in SectionsOrder |

Section order and design live in `RenderingInformation/Design`.

## Design options (Select template step)

| Setting | XML | Values seen / offered |
|---|---|---|
| Template | `<Template>` | `Template1` to `Template4` |
| Colour | `<Color>` | `Default`, `DarkGreen` (confirmed). Swatch names in the editor: dark-blue, light-blue, dark-green, light-green, dark-purple, light-purple; the other codes are presumably `DarkBlue`, `LightBlue`, `LightGreen`, `DarkPurple`, `LightPurple` (unconfirmed) |
| Text size | `<FontSize>` | `Small`, `Medium`, `Large` |
| Europass logo | `<Logo>` | `FirstPage`, `AllPages` (confirmed); "No" not captured |
| Page numbers | `<PageNumbers>` | `true` / `false` |
| Closing statement | `RenderingInformation/ClosingStatement` (after `</Design>`) | `<Statement>`, `<Place>`, `<Date><hr:FormattedDateTime>` (confirmed) |

## The four templates

All use the Open Sans font and the EU flag plus purple "europass" logo at the top right.

1. **Template1 (classic):** grey header band with the name and contact line. Section titles in bold
   capitals with a grey bullet and rule. Each entry has a date line, then a bold title, with a rule under each entry.
2. **Template2 (sidebar):** left grey column with the name and CONTACT block, with icons. The right column has
   light capital section titles and a blue vertical timeline with dots. Dates are blue.
3. **Template3 (framed):** light blue page border with corner tabs. Name and section titles are blue. Dates appear
   in square brackets, `[ 2019 – 2023 ]`, and the organisation is shown in italics with a building icon.
4. **Template4 (two-column labels):** section titles in blue, right-aligned in a left label column, with dates in
   brackets in the same column. Content sits on the right, with "City: … | Country: …" detail lines.

## Length rule (for Erasmus and other applications)

- **Official Europass instructions:** two A4 pages are usually enough, and do not exceed three.
  Some countries consider three pages too long.
- **Erasmus Mundus and European master's programmes** set their own limits, usually 2 pages and sometimes 3
  (for example, GLODEP requires Europass with at most 3 A4 pages). The programme's call text always wins.
- **Measured:** A real 3-page academic CV, with no descriptions, is 4 pages in Templates 1, 3 and 4 and
  5 pages in Template 2. A 3-page traditional CV grows by 1-3 pages in Europass.

So the skill must do the following:
1. Ask for, or look up, the target programme's page limit. Default to 2 pages, with 3 as the hard maximum.
2. Prefer Template 1 or 3, the densest layouts. Template 2 (sidebar) costs about one extra page. Consider the
   `Small` font size.
3. Condense to fit, without inventing anything:
   - Keep the items that matter most for the target (for a neuroscience programme: neuro schools,
     neuro-relevant research and publications).
   - Merge minor items into one line.
   - Cut descriptions to 1-2 lines.
   - Turn long technique lists into a few grouped skill tags.
   - Drop items that duplicate others (for example, an award line that repeats a school entry).
4. Report what was cut, so the applicant can restore anything they want.
5. Check the page count on the site's own PDF after import. That is the only exact measure.

## What the importer changed (full CV upload, Dec 2026)

Comparing what the site kept (its export) with the uploaded file:

- **Kept:** work entries with bullets, both degrees, all awards, publications, languages, skills, the membership
  and all 13 conference entries.
- **Dropped without warning:**
  - every `Description` on conference entries
  - `oa:Description` on education entries
  - `Date` and `Description` inside `Others/Other`
- **Only the last `Other` survived** out of four, because they were all inside one `<Others>` block.
  The all-sections export shows the right shape: **one `<Others>` block per entry**, each repeating the section
  `<Title>`, with one `<Other>` inside.
- **Why the descriptions were dropped:** the elements were in the wrong place or order. The all-sections export shows:
  education descriptions go in `EducationDegree/OccupationalSkillsCovered`, and conference `Description` comes
  after `Location`.
- **Dates were normalised** to full dates: `2025-07` became `2025-07-01`, and `2026` became `2026-01-01`.
  Empty publication fields were removed.

**Re-test with the fixed generator (Dec 2026): nothing lost.** The re-test kept:
- all 4 custom entries, as 4 `Others` blocks
- both education descriptions, in `OccupationalSkillsCovered`
- descriptions on all 11 of the 13 conferences that have one
- 4 jobs, 6 publications, 6 awards, 24 skills and 1 membership

With everything kept, the CV is **5 pages** in Template1 at Medium text size, so condensing is required.

The skill must therefore:
1. Use only element shapes confirmed by a real export.
2. Compare the post-import export with the source and report anything lost.

## Coverage: every section the editor offers

| Editor section | XML element (status) | Fields in the editor |
|---|---|---|
| Work experience | `EmploymentHistory` (confirmed, description kept) | title, employer, city, country, dates, description |
| Education and training | `EducationHistory` (confirmed) | title, organisation, field of study, website, EQF, city, country, dates, more details |
| Language skills | `PrimaryLanguageCode` + `PersonQualifications` (confirmed) | mother tongue, CEFR grid |
| Skills | `Skills/PersonCompetency` (confirmed) | tags |
| Publications | `PublicationHistory` (confirmed) | title, year, authors, journal, volume, reference |
| Conferences and seminars | `ConferencesAndSeminars` (confirmed) | title, dates, location, description, link |
| Honours and awards | `Certifications/Certification` (confirmed) | title, institution, date, description, link |
| Networks and memberships | `NetworksAndMemberships` (confirmed) | organisation, location, dates, description, link |
| Other (custom) | `Others`, one block per entry (confirmed) | title, dates, description, link |
| Certifications | `CourseCertifications` (confirmed) | title, issuing organisation, issue date, mode of learning, description, link |
| Projects | `Projects/Project` (confirmed) | title, dates, ongoing, description, link |
| Volunteering | `VoluntaryWorks/VoluntaryWork` (confirmed) | title, location, dates, ongoing, description, link |
| Recommendations | `EmploymentReferences/Referee` (confirmed) | name, role, email, phone, description, link |
| Creative works | `CreativeWorks/CreativeWork` (confirmed) | title, dates, ongoing, description, link |
| Social and political activities | `SocialAndPoliticalActivities` (confirmed) | title, location, dates, ongoing, description, link |
| Hobbies and interests | `HobbiesAndInterests/HobbyOrInterest` (confirmed) | title, description, link |
| Driving licence | `eures:Licenses/eures:License` (confirmed) | category tick boxes plus free text |
| Digital Skills Test results | not offered in this editor | none |

All rows marked confirmed come from real site exports (`AllSectionsTest`, Dec 2026, Template1).

## Confirmed element shapes (all-sections export)

Child order matters: the importer drops elements that are out of place. `D` below stands for
`<Date><StartDate><hr:FormattedDateTime>YYYY[-MM[-DD]]</hr:FormattedDateTime></StartDate><EndDate>…</EndDate><Ongoing>false</Ongoing></Date>`.
`HTML` stands for escaped Quill HTML such as `&lt;p&gt;…&lt;/p&gt;`.

- **Order inside `CandidateProfile`:** `hr:ExecutiveSummary`, `EmploymentHistory`, `EducationHistory`,
  `eures:Licenses`, `Certifications`, `PublicationHistory`, `PersonQualifications`, `EmploymentReferences`,
  `HobbiesAndInterests`, `CreativeWorks`, `Projects`, `SocialAndPoliticalActivities`, `Skills`,
  `NetworksAndMemberships`, `ConferencesAndSeminars`, `VoluntaryWorks`, `CourseCertifications`, then one `Others`
  per custom entry.
- **About me:** `hr:ExecutiveSummary` (HTML).
- **Education:** `hr:OrganizationName`, `OrganizationContact` (a `Communication/Address/oa:CityName` block, plus a
  `Communication` block with `ChannelCode` Web and `oa:URI` for the website), `EducationLevelCode`,
  `AttendancePeriod{StartDate, EndDate, Ongoing}`, then `EducationDegree{hr:DegreeName, FinalGrade/hr:ScoreText,
  Thesis, OccupationalSkillsCovered (HTML = the description), NationalClassification, CreditType, NumberOfCredit}`,
  then `Link`.
- **Conference:** `Title`, `D`, `Location`, `Description` (HTML), `Link`.
- **Membership:** `Activity{Title, D, Description}`, then `Location` (outside Activity).
- **Social/political:** `Activity{Title, D, Description, Link}`, then `Location`.
- **Projects, Creative works:** `Title`, `D`, `Description`, `Link`.
- **Volunteering:** `Title`, `D`, `Description`, `Link`. Location tag not captured; the test typed it into the title by accident.
- **Course certification:** `Title`, `eures:FirstIssuedDate/hr:FormattedDateTime`, `ModeOfLearning` (lowercase:
  workBased, projectBased, presential, online, hybrid, blended, researchLabBased), `oa:Description`, `Link`.
  The issuing-organisation tag was not captured, because the test typed it into the title.
- **Recommendation:** `Referee{eures:PersonName/oa:GivenName, Communication(Email, oa:URI),
  Communication(Telephone, CountryDialing, oa:DialNumber, CountryCode), hr:Comment (HTML), Role, Link}`.
- **Hobby:** `Title`, `Description`, `Link`.
- **Driving licence:** `eures:License/hr:LicenseTypeCode` per category (`A1`, `B`…), and free text goes in the same tag.
- **Other (custom):** `<Others><Title>Section</Title><Other><Title/>D<Description/><Link/></Other></Others>`, repeated per entry.
- **SectionsOrder keys:** certifications, projects, volunteering, recommendation, creative-works,
  social-or-political-activity, hobbies-interests, driving-licence, conference-seminar, education-training,
  membership, work-experience, publication, honour-award, language, profile-skills; a custom section uses its
  title plus `<Custom>true</Custom>`.
- **Year-only dates** (`2016`) are stored as typed when the editor gets only a year.

## Language codes

The site uses **ISO 639-2/B** (bibliographic) codes. This is confirmed: French is exported as `fre`, and `fra`
renders as "??? GLOBAL.LANGUAGE.FRA???". About 20 languages differ between B and T, e.g. ger/deu, dut/nld,
chi/zho, per/fas, gre/ell, cze/ces, slo/slk, rum/ron, alb/sqi, arm/hye, geo/kat, ice/isl, mac/mkd, may/msa,
wel/cym, baq/eus, bur/mya, tib/bod and mao/mri. `build_xml.py` maps them.

## Still to capture

- The tags for the volunteering location and the certification issuing organisation. Both test values ran into the title field.
- The XML codes for the colours other than DarkGreen, and for logo "No".

