---
name: cv-to-europass
description: Convert any CV or resume (PDF, Word, text, or an existing Europass PDF/XML) into a Europass XML file that fills in every section of the official Europass CV editor in one upload, then guide the applicant through importing it, choosing one of the four Europass templates by length and content, and downloading the official PDF from the Europass site. Includes a page-length estimate per template against the 2-3 page limit that Erasmus Mundus, EU master's/PhD programmes and EU jobs usually set, and advice on what to cut. Use this whenever someone mentions Europass, a "European CV/EU CV format", Erasmus or EU applications that ask for a Europass CV, importing a CV into europass.europa.eu, or shortening a Europass CV, even if they do not say "Europass" explicitly but describe the EU standard CV format.
---

# CV to Europass

Turn an applicant's CV into one Europass XML file. They upload it to the official Europass editor,
which fills in every section for them. You then help them choose a template and fit the page limit,
and they download the official PDF from the Europass site.

You do not make the final CV. The Europass site does: it shows the real templates, and its PDF is
the one to submit. Your job is a correct XML file, honest advice on length and content, and clear
steps. The XML matters most, because the Europass importer silently drops anything it does not
recognise, and the applicant may never notice what went missing.

## What you produce

In an output folder (ask where, or use the current directory):

| File | What it is |
|---|---|
| `europass_cv.xml` | The file to upload to the Europass editor. It opens with the recommended template selected. |
| `length_report.md` | Expected pages per template, whether each fits the limit, and where the length comes from. |
| `cv.json` | Your working copy of the CV in the canonical format (`references/cv_schema.md`). |

Do not make PDFs or mock-ups of the templates. The applicant sees the real ones on the site.

## Workflow

### 1. Read the CV into `cv.json`

- **Existing Europass PDF or XML:** run `python scripts/xml_to_json.py INPUT OUT/cv.json`, then review.
- **Anything else:** read the CV yourself (for PDF/DOCX use whatever reading tools you have) and write
  `cv.json` following `references/cv_schema.md`. Read the mapping table there: it says which Europass
  section each kind of CV item belongs in, and some choices are not obvious (schools and workshops go
  in `conferences`, talks and reviewing in `custom_sections`).

Faithfulness rules, because this is someone's application document:
- Copy wording, names, dates and numbers exactly. Do not add achievements, polish claims, or guess
  missing dates. A month that is not in the CV stays absent.
- One-off events (a school, a conference, an award) get `start` only, with no `end` key. Only
  something still going on gets `"end": "present"`, which the site shows as "Current".
- If something is ambiguous (which section, an unclear date), make a sensible choice and list it in
  your final message so the applicant can check it.
- Keep the applicant's section order where possible (`order` in the JSON); Europass lets them change it.

### 2. Ask what the CV is for and the page limit (if you don't know)

The target decides both the length and what is worth keeping. If they don't know the limit:
**2 pages is the target and 3 the maximum**. That is the official Europass guidance and the usual
limit in Erasmus Mundus and EU programme calls. The call text always wins.

### 3. Measure the templates and write the XML

```
python scripts/measure_templates.py OUT/cv.json OUT --limit 2
```

This estimates the page count of each template at the site's default (Medium) text size, writes
`length_report.md`, and writes `europass_cv.xml` with the recommended template preselected (the
shortest that fits, or the shortest overall). `--template N` preselects another one. Requires
`reportlab` (`pip install reportlab`). For CVs in non-Latin scripts add
`--font-file path/to/a-unicode.ttf` so the measurement uses the right characters.

### 4. Advise on the template, then let the applicant decide on the site

Show a short table (template, expected pages, fits?, one-line style) and recommend one with the reason,
for example "Templates 1 and 4 come out at 2 pages; Template 2's sidebar makes it a page longer". The
applicant makes the final choice on the site, where they can preview all four with their own content.
Style is personal, and some calls ask for a particular look.

Template character, so you can describe them:
1. **Classic:** grey header band, bold capital section titles. Densest and most formal.
2. **Sidebar:** contact details in a grey left column, timeline on the right. Modern, usually the longest.
3. **Framed:** light-blue border, blue headings, dates in brackets.
4. **Label column:** section titles and dates on the left. Very scannable.

Mention content too, when it helps the target: repeated bullets across jobs, skills that repeat job
bullets, items that don't serve this application.

### 5. If it is too long, offer to condense, with their consent

If no template fits, explain where the length comes from (the report's "where the length comes from"
list) and propose specific cuts, most valuable first:
1. Choose Small text size on the site's Select template step (often saves about half a page).
2. Shorten descriptions to their 1-2 strongest bullets, keeping the ones relevant to the target.
3. Drop duplicates (an award that repeats a school entry, the same course listed twice).
4. Group long skill lists into a few tags.
5. Shorten author lists to "First A, ..., Applicant A, et al.".
6. Remove items that do not serve the target application.

Never cut silently. List exactly what you removed or shortened, keep the full version
(`cv_full.json`), and re-run step 3 on the condensed `cv.json`. The applicant can also cut on the site
itself after importing; everything stays editable there.

### 6. Guide the upload and the download

Give these steps, in this form:
1. Open https://europa.eu/europass/eportfolio/screen/cv-editor (no account needed; signing in to a
   free Europass account lets them save the CV online).
2. Choose **Start from a Europass CV**, then **Select file**, and pick `europass_cv.xml`. Every section
   fills in.
3. Check each section and fix anything in the editor. Add a photo in Personal information if the call
   wants one (the XML carries no photo).
4. Click **Next** to **Select template**. Click through the four templates and watch the page count;
   set the text size, colour, logo and page numbers there.
5. On **Save**, type a name and click **Download**. That PDF is the official Europass CV to submit.

Then offer a check. If they send back the downloaded PDF, run:
```
python scripts/compare_cv.py OUT/cv.json DOWNLOADED.pdf
```
It lists anything the site dropped or changed. Report the real page count of their PDF too.

## Things to be honest about

- Page counts are estimates, calibrated against real site PDFs at Medium text size to within about
  half a page. Small and Large are rougher. The site's own preview is the final word.
- If an import fails or loses data, read `references/europass_format.md` ("What the importer changed",
  "Confirmed element shapes") before changing `build_xml.py`. The Europass format has changed before,
  and element order matters.

## Reference files

- `references/cv_schema.md`: the JSON format, mapping table and test-score-to-CEFR guide. Read it before writing `cv.json`.
- `references/europass_format.md`: the site's XML format as observed in real exports, design options, length
  guidance, known importer behaviour. Read it when debugging an import or extending the generator.
- `scripts/build_xml.py`: writes the XML (used by `measure_templates.py`; `--all` writes one per template).
