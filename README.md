# CV to Europass: a Claude skill

By Youssef El-Sherif.

Give Claude any CV (PDF, Word, plain text, or an existing Europass PDF) and it gives you:

- **One Europass XML file.** Upload it to the official Europass editor and every section fills in:
  personal details, jobs, education, languages, publications, skills and the rest. No typing.
- **Advice on length and content**: the expected page count of each of the four Europass templates,
  whether each fits the limit (2 pages by default, never more than 3), which sections make it long,
  and what to cut. Claude only cuts with your OK and lists every cut.
- **Step-by-step upload instructions.**

You choose the template and download the official PDF on the Europass site itself, where you can
see all four templates with your own content.

## Download

**[Download cv-to-europass.skill](https://github.com/YoussefElsherifBiomed/cv-to-europass/releases/latest/download/cv-to-europass.skill)**
(latest release). This is the file you install.

The `cv-to-europass/` folder in this repository is the skill's source: `SKILL.md`, `scripts/`,
`references/` and `evals/` (test cases).

## Install

### In the Claude app (claude.ai, desktop or web)

1. Turn on code execution: **Settings > Capabilities > Code execution and file creation** (called
   **Create and edit files** in newer layouts). On a Team or Enterprise plan your admin may need to allow skills.
2. Click **Plugins** in the sidebar, then **Add**, then **Upload plugin**, and choose the downloaded
   `cv-to-europass.skill`. If your sidebar shows **Customize** instead: **Customize > Skills**, click **+**,
   then **Create skill**, then **Upload a skill**.
3. Make sure the skill is switched on under **Customize > Skills**.

You can also open the `.skill` file's card in a Claude conversation and use its save button, if your
organisation allows it.

### In Claude Code

Copy the `cv-to-europass` folder (the source folder, not the `.skill` file) into your skills folder:

- For you, in every project: `%USERPROFILE%\.claude\skills\cv-to-europass` on Windows,
  `~/.claude/skills/cv-to-europass` on macOS and Linux.
- For one project only: `<project>\.claude\skills\cv-to-europass`.

For example, after downloading this repository (Code, then Download ZIP, and unzip it), in PowerShell
from the unzipped folder:

```powershell
Copy-Item -Recurse ".\cv-to-europass" "$HOME\.claude\skills\cv-to-europass"
```

Start a new Claude Code session afterwards so it picks the skill up.

### Python packages

The scripts need Python 3.10 or later with two packages (`reportlab` to estimate page counts, `pypdf`
to read Europass PDFs). The Claude app's code environment usually has them already; on your own
computer, install them once:

```powershell
python -m pip install reportlab pypdf
```

## Use

Just ask. For example:

- "Turn my CV into a Europass CV" (and attach the CV)
- "This Erasmus Mundus call wants a Europass CV of at most 2 pages. Here's my CV."
- "Here's my old Europass PDF, make it fit in 2 pages"

Claude asks what the CV is for and the page limit if you don't say, then recommends a template. To
get the official PDF:

1. Open https://europa.eu/europass/eportfolio/screen/cv-editor
2. Choose **Start from a Europass CV**, then **Select file**, and pick `europass_cv.xml`.
3. Check and edit anything, and add a photo if you want one.
4. On **Select template**, click through the four templates, pick one, and set the text size, colour and logo.
5. On **Save**, type a name and click **Download**.

If you send that downloaded PDF back to Claude, it can check that nothing was lost in the import.

## Good to know

- Page counts are estimates for the site's default **Medium** text size. They matched the real
  Europass PDFs we tested; Small and Large are rougher. The site's preview is the final word.
- Nothing is invented: Claude copies your wording and dates, and asks before cutting anything.
- This is an independent tool, not an official Europass or European Union product.
