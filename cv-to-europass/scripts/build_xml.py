"""Turn a canonical CV JSON (see references/cv_schema.md) into Europass XML the
Europass CV editor imports ("Start from a Europass CV").

Every element shape and child order here was copied from real exports of the
Europass editor (Dec 2026). The importer silently drops elements that are out of
place, so do not reorder children without re-testing an import.

Usage:
  python build_xml.py cv.json OUT.xml [--template 1|2|3|4] [--font Small|Medium|Large]
         [--color Default|DarkGreen|...] [--logo FirstPage|AllPages] [--page-numbers]
  python build_xml.py cv.json OUTDIR --all     # writes europass_template1..4.xml
"""
import json
import os
import sys
from xml.sax.saxutils import escape

# ISO 639-2/T -> 639-2/B. The Europass renderer only knows the B codes
# (confirmed: "fra" renders as "???", "fre" works).
T_TO_B = {"sqi": "alb", "hye": "arm", "eus": "baq", "mya": "bur", "zho": "chi", "ces": "cze",
          "nld": "dut", "fra": "fre", "kat": "geo", "deu": "ger", "ell": "gre", "isl": "ice",
          "mkd": "mac", "mri": "mao", "msa": "may", "fas": "per", "ron": "rum", "slk": "slo",
          "bod": "tib", "cym": "wel"}
# ISO 639-1 -> 639-2/B for the common cases, so a CV JSON may use "en", "fr", ...
ONE_TO_B = {"ar": "ara", "en": "eng", "fr": "fre", "de": "ger", "es": "spa", "it": "ita",
            "pt": "por", "nl": "dut", "ru": "rus", "zh": "chi", "ja": "jpn", "ko": "kor",
            "tr": "tur", "fa": "per", "el": "gre", "pl": "pol", "ro": "rum", "sv": "swe",
            "da": "dan", "fi": "fin", "no": "nor", "cs": "cze", "sk": "slo", "hu": "hun",
            "uk": "ukr", "he": "heb", "hi": "hin", "ur": "urd", "bn": "ben", "id": "ind",
            "ms": "may", "sw": "swa", "bg": "bul", "hr": "hrv", "sr": "srp", "sl": "slv",
            "lt": "lit", "lv": "lav", "et": "est", "ga": "gle", "mt": "mlt", "sq": "alb",
            "hy": "arm", "ka": "geo", "is": "ice", "mk": "mac", "cy": "wel", "eu": "baq",
            "ca": "cat", "gl": "glg", "th": "tha", "vi": "vie", "ta": "tam", "am": "amh",
            "yo": "yor", "ig": "ibo", "ha": "hau", "zu": "zul", "so": "som", "ps": "pus", "ku": "kur",
            "ne": "nep"}

CEF = [("listening", "CEF-Understanding-Listening"), ("reading", "CEF-Understanding-Reading"),
       ("spoken_interaction", "CEF-Speaking-Interaction"), ("spoken_production", "CEF-Speaking-Production"),
       ("writing", "CEF-Writing-Production")]

SECTION_KEYS = {  # canonical JSON key -> SectionsOrder key used by the editor
    "education": "education-training", "work": "work-experience", "skills": "profile-skills",
    "languages": "language", "publications": "publication", "conferences": "conference-seminar",
    "honours": "honour-award", "memberships": "membership", "certifications": "certifications",
    "projects": "projects", "volunteering": "volunteering", "recommendations": "recommendation",
    "creative_works": "creative-works", "social_political": "social-or-political-activity",
    "hobbies": "hobbies-interests", "driving_licences": "driving-licence"}
DEFAULT_ORDER = ["work", "education", "languages", "skills", "publications", "conferences", "honours",
                 "certifications", "projects", "memberships", "volunteering", "social_political",
                 "creative_works", "recommendations", "hobbies", "driving_licences"]


def lang_code(c):
    c = (c or "").strip().lower()
    if len(c) == 2:
        return ONE_TO_B.get(c, c)
    return T_TO_B.get(c, c)


def x(s):
    return escape(str(s)) if s is not None else ""


def rich(e):
    """Description of an entry as escaped Quill HTML: bullets become a list, text a paragraph."""
    bullets = [b for b in (e.get("bullets") or []) if b]
    text = e.get("text") or e.get("description") or ""
    html = ""
    if text:
        html += "".join(f"<p>{escape(p)}</p>" for p in str(text).split("\n") if p.strip())
    if bullets:
        html += "<ol>" + "".join(f'<li data-list="bullet"><span class="ql-ui"></span>{escape(b)}</li>'
                                 for b in bullets) + "</ol>"
    return escape(html)


def has_desc(e):
    return bool(e.get("bullets") or e.get("text") or e.get("description"))


def fdt(tag, v, pre=""):
    return f"<{pre}{tag}><hr:FormattedDateTime>{x(v)}</hr:FormattedDateTime></{pre}{tag}>" if v else ""


def date_block(e, tag="Date"):
    """<Date> with StartDate/EndDate/Ongoing. end == null or "present" means ongoing;
    no "end" key at all means a one-off event (start date only, not ongoing)."""
    start, end = e.get("start"), e.get("end")
    if not start and not end:
        return ""
    ongoing = "end" in e and end in (None, "", "present", "current") and bool(start)
    s = fdt("StartDate", start) + ("" if ongoing else fdt("EndDate", end))
    return f"<{tag}>{s}<Ongoing>{'true' if ongoing else 'false'}</Ongoing></{tag}>"


def link(e):
    return f"<Link>{x(e['link'])}</Link>" if e.get("link") else ""


def build(cv, template="1", font="Medium", color="Default", logo="FirstPage", page_numbers=False,
          closing=None):
    L = []
    a = L.append
    p = cv.get("person", {})
    given, family = x(p.get("first_name", "")), x(p.get("last_name", ""))
    email = p.get("email")

    a('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>')
    a('<Candidate xsi:schemaLocation="http://www.europass.eu/1.0 Candidate.xsd" xmlns="http://www.europass.eu/1.0" '
      'xmlns:oa="http://www.openapplications.org/oagis/9" xmlns:eures="http://www.europass_eures.eu/1.0" '
      'xmlns:hr="http://www.hr-xml.org/3" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">')
    a('<hr:DocumentID schemeID="Test-0001" schemeName="DocumentIdentifier" schemeAgencyName="EUROPASS" schemeVersionID="4.0"/>')
    mail = f'<Communication><ChannelCode>Email</ChannelCode><oa:URI>{x(email)}</oa:URI></Communication>' if email else ""
    a('<CandidateSupplier><hr:PartyID schemeID="Test-0001" schemeName="PartyID" schemeAgencyName="EUROPASS" '
      'schemeVersionID="1.0"/><hr:PartyName>Owner</hr:PartyName><PersonContact><PersonName>'
      f'<oa:GivenName>{given}</oa:GivenName><hr:FamilyName>{family}</hr:FamilyName></PersonName>{mail}'
      '</PersonContact><hr:PrecedenceCode>1</hr:PrecedenceCode></CandidateSupplier>')

    # ---------------- person
    a('<CandidatePerson>')
    a(f'<PersonName><oa:GivenName>{given}</oa:GivenName><hr:FamilyName>{family}</hr:FamilyName></PersonName>')
    a(mail)
    for w in p.get("websites", []):
        url = w["url"] if isinstance(w, dict) else w
        a(f'<Communication><ChannelCode>Web</ChannelCode><oa:URI>{x(url)}</oa:URI></Communication>')
    if p.get("linkedin"):
        li = p["linkedin"]
        user = li.rstrip("/").split("/")[-1]
        url = li if li.startswith("http") else f"https://www.linkedin.com/in/{user}/"
        a(f'<Communication><ChannelCode>Social Media</ChannelCode><MediaUsername>{x(user)}</MediaUsername>'
          f'<UseCode>linkedin</UseCode><oa:URI>{x(url)}</oa:URI></Communication>')
    if p.get("phone"):
        cc = (p.get("country_code") or "").lower()
        dial = f'<CountryDialing>{x(p["phone_country_dialing"])}</CountryDialing>' if p.get("phone_country_dialing") else ""
        a(f'<Communication><ChannelCode>Telephone</ChannelCode><UseCode>mobile</UseCode>{dial}'
          f'<oa:DialNumber>{x(p["phone"])}</oa:DialNumber>' + (f'<CountryCode>{cc}</CountryCode>' if cc else "") +
          '</Communication>')
    ad = p.get("address") or {}
    if ad:
        a('<Communication><UseCode>home</UseCode><Address type="home">' +
          (f'<oa:AddressLine>{x(ad["line"])}</oa:AddressLine>' if ad.get("line") else "") +
          (f'<oa:CityName>{x(ad["city"])}</oa:CityName>' if ad.get("city") else "") +
          (f'<CountryCode>{x(ad["country_code"].lower())}</CountryCode>' if ad.get("country_code") else "") +
          (f'<oa:PostalCode>{x(ad["postcode"])}</oa:PostalCode>' if ad.get("postcode") else "") +
          '</Address></Communication>')
    a(f'<hr:BirthDate>{x(p.get("birth_date", ""))}</hr:BirthDate>')
    for m in cv.get("mother_tongues", []):
        a(f'<PrimaryLanguageCode name="NORMAL">{lang_code(m)}</PrimaryLanguageCode>')
    a('</CandidatePerson>')

    # ---------------- profile (child order matters)
    a('<CandidateProfile languageCode="en">')
    a('<hr:ID schemeID="Test-0001" schemeName="CandidateProfileID" schemeAgencyName="EUROPASS" schemeVersionID="1.0"/>')
    if cv.get("about"):
        a(f'<hr:ExecutiveSummary>{rich({"text": cv["about"]})}</hr:ExecutiveSummary>')

    a('<EmploymentHistory>')
    for w in cv.get("work", []):
        city, cc = x(w.get("city", "")), x((w.get("country_code") or "").lower())
        cur = w.get("end") in (None, "", "present", "current")
        a(f'<EmployerHistory><hr:OrganizationName>{x(w.get("employer", ""))}</hr:OrganizationName>'
          f'<OrganizationContact><Communication><Address><oa:CityName>{city}</oa:CityName>'
          f'<CountryCode>{cc}</CountryCode></Address></Communication></OrganizationContact>'
          f'<PositionHistory><PositionTitle typeCode="FREETEXT">{x(w.get("title", ""))}</PositionTitle>'
          '<eures:EmploymentPeriod>' + fdt("StartDate", w.get("start"), "eures:") +
          ("" if cur else fdt("EndDate", w.get("end"), "eures:")) +
          f'<hr:CurrentIndicator>{"true" if cur else "false"}</hr:CurrentIndicator></eures:EmploymentPeriod>' +
          (f'<oa:Description>{rich(w)}</oa:Description>' if has_desc(w) else "") +
          f'<City>{city}</City><Country>{cc}</Country></PositionHistory></EmployerHistory>')
    a('</EmploymentHistory>')

    a('<EducationHistory>')
    for e in cv.get("education", []):
        comm = (f'<Communication><Address>' +
                (f'<oa:CityName>{x(e["city"])}</oa:CityName>' if e.get("city") else "") +
                (f'<CountryCode>{x(e["country_code"].lower())}</CountryCode>' if e.get("country_code") else "") +
                '</Address></Communication>')
        if e.get("website"):
            comm += f'<Communication><ChannelCode>Web</ChannelCode><oa:URI>{x(e["website"])}</oa:URI></Communication>'
        ongoing = "end" in e and e.get("end") in (None, "", "present", "current") and bool(e.get("start"))
        a(f'<EducationOrganizationAttendance><hr:OrganizationName>{x(e.get("organisation", ""))}</hr:OrganizationName>'
          f'<OrganizationContact>{comm}</OrganizationContact>' +
          (f'<EducationLevelCode>{x(e["eqf"])}</EducationLevelCode>' if e.get("eqf") else "") +
          '<AttendancePeriod>' + fdt("StartDate", e.get("start")) + ("" if ongoing else fdt("EndDate", e.get("end"))) +
          f'<Ongoing>{"true" if ongoing else "false"}</Ongoing></AttendancePeriod>'
          f'<EducationDegree><hr:DegreeName>{x(e.get("degree", ""))}</hr:DegreeName>' +
          (f'<FinalGrade><hr:ScoreText>{x(e["grade"])}</hr:ScoreText></FinalGrade>' if e.get("grade") else "") +
          (f'<Thesis>{x(e["thesis"])}</Thesis>' if e.get("thesis") else "") +
          (f'<OccupationalSkillsCovered>{rich(e)}</OccupationalSkillsCovered>' if has_desc(e) else "") +
          '<NationalClassification></NationalClassification><CreditType></CreditType>'
          '<NumberOfCredit></NumberOfCredit></EducationDegree>' + link(e) + '</EducationOrganizationAttendance>')
    a('</EducationHistory>')

    lic = cv.get("driving_licences", [])
    a('<eures:Licenses>' + "".join(f'<eures:License><hr:LicenseTypeCode>{x(c)}</hr:LicenseTypeCode></eures:License>'
                                   for c in lic) + '</eures:Licenses>' if lic else '<eures:Licenses/>')

    a('<Certifications>')  # = Honours and awards
    for h in cv.get("honours", []):
        a(f'<Certification><hr:CertificationName>{x(h.get("title", ""))}</hr:CertificationName>' +
          fdt("FirstIssuedDate", h.get("date"), "eures:") +
          (f'<eures:IssuingAuthority><oa:Name>{x(h["issuer"])}</oa:Name></eures:IssuingAuthority>' if h.get("issuer") else "") +
          (f'<oa:Description>{rich(h)}</oa:Description>' if has_desc(h) else "") + link(h) + '</Certification>')
    a('</Certifications>')

    a('<PublicationHistory>')
    for u in cv.get("publications", []):
        a('<Publication>' + f'<Title>{x(u.get("title", ""))}</Title>' +
          (f'<Year>{x(u["year"])}</Year>' if u.get("year") else "") +
          (f'<Reference>{x(u["reference"])}</Reference>' if u.get("reference") else "") +
          (f'<Authors>{x(u["authors"])}</Authors>' if u.get("authors") else "") +
          (f'<Journal>{x(u["journal"])}</Journal>' if u.get("journal") else "") +
          (f'<Publisher>{x(u["publisher"])}</Publisher>' if u.get("publisher") else "") +
          (f'<Volume>{x(u["volume"])}</Volume>' if u.get("volume") else "") + '</Publication>')
    a('</PublicationHistory>')

    a('<PersonQualifications>')
    for l in cv.get("languages", []):
        a(f'<PersonCompetency><CompetencyID schemeName="NORMAL">{lang_code(l["code"])}</CompetencyID>'
          '<hr:TaxonomyID>language</hr:TaxonomyID>')
        for key, dim in CEF:
            lvl = l.get(key) or l.get("level")
            a(f'<eures:CompetencyDimension><hr:CompetencyDimensionTypeCode>{dim}</hr:CompetencyDimensionTypeCode>' +
              (f'<eures:Score><hr:ScoreText>{x(lvl)}</hr:ScoreText></eures:Score>' if lvl else "") +
              '</eures:CompetencyDimension>')
        a('</PersonCompetency>')
    a('</PersonQualifications>')

    recs = cv.get("recommendations", [])
    if recs:
        a('<EmploymentReferences>')
        for r in recs:
            a('<Referee><eures:PersonName>' + f'<oa:GivenName>{x(r.get("name", ""))}</oa:GivenName></eures:PersonName>' +
              (f'<Communication><ChannelCode>Email</ChannelCode><oa:URI>{x(r["email"])}</oa:URI></Communication>' if r.get("email") else "") +
              (f'<hr:Comment>{rich(r)}</hr:Comment>' if has_desc(r) else "") +
              (f'<Role>{x(r["role"])}</Role>' if r.get("role") else "") + link(r) + '</Referee>')
        a('</EmploymentReferences>')
    else:
        a('<EmploymentReferences/>')

    def activity_list(outer, inner, items):
        if not items:
            a(f'<{outer}/>')
            return
        a(f'<{outer}>')
        for e in items:
            a(f'<{inner}><Title>{x(e.get("title", ""))}</Title>' + date_block(e) +
              (f'<Description>{rich(e)}</Description>' if has_desc(e) else "") + link(e) + f'</{inner}>')
        a(f'</{outer}>')

    hob = cv.get("hobbies", [])
    if hob:
        a('<HobbiesAndInterests>' + "".join(
            f'<HobbyOrInterest><Title>{x(h.get("title", ""))}</Title>' +
            (f'<Description>{rich(h)}</Description>' if has_desc(h) else "") + link(h) + '</HobbyOrInterest>'
            for h in hob) + '</HobbiesAndInterests>')
    activity_list("CreativeWorks", "CreativeWork", cv.get("creative_works", []))
    activity_list("Projects", "Project", cv.get("projects", []))

    sp = cv.get("social_political", [])
    if sp:
        a('<SocialAndPoliticalActivities>')
        for e in sp:
            a(f'<SocialAndPoliticalActivity><Activity><Title>{x(e.get("title", ""))}</Title>' + date_block(e) +
              (f'<Description>{rich(e)}</Description>' if has_desc(e) else "") + link(e) + '</Activity>' +
              (f'<Location>{x(e["location"])}</Location>' if e.get("location") else "") + '</SocialAndPoliticalActivity>')
        a('</SocialAndPoliticalActivities>')
    else:
        a('<SocialAndPoliticalActivities/>')

    a('<Skills>' + "".join(
        f'<PersonCompetency><hr:TaxonomyID>Digital_Skill</hr:TaxonomyID><hr:CompetencyName>{x(s)}</hr:CompetencyName></PersonCompetency>'
        for s in cv.get("skills", [])) + '</Skills>')

    mem = cv.get("memberships", [])
    if mem:
        a('<NetworksAndMemberships>')
        for e in mem:
            a(f'<NetworkAndMembership><Activity><Title>{x(e.get("title", ""))}</Title>' + date_block(e) +
              (f'<Description>{rich(e)}</Description>' if has_desc(e) else "") + '</Activity>' +
              (f'<Location>{x(e["location"])}</Location>' if e.get("location") else "") + '</NetworkAndMembership>')
        a('</NetworksAndMemberships>')
    else:
        a('<NetworksAndMemberships/>')

    conf = cv.get("conferences", [])
    if conf:
        a('<ConferencesAndSeminars>')
        for e in conf:  # Location must come before Description
            a(f'<ConferenceAndSeminar><Title>{x(e.get("title", ""))}</Title>' + date_block(e) +
              (f'<Location>{x(e["location"])}</Location>' if e.get("location") else "") +
              (f'<Description>{rich(e)}</Description>' if has_desc(e) else "") + link(e) + '</ConferenceAndSeminar>')
        a('</ConferencesAndSeminars>')
    else:
        a('<ConferencesAndSeminars/>')

    activity_list("VoluntaryWorks", "VoluntaryWork", cv.get("volunteering", []))

    certs = cv.get("certifications", [])
    if certs:
        a('<CourseCertifications>')
        for c in certs:
            title = c.get("title", "") + (f", {c['issuer']}" if c.get("issuer") else "")
            a(f'<CourseCertification><Title>{x(title)}</Title>' + fdt("FirstIssuedDate", c.get("date"), "eures:") +
              (f'<ModeOfLearning>{x(c["mode"])}</ModeOfLearning>' if c.get("mode") else "") +
              (f'<oa:Description>{rich(c)}</oa:Description>' if has_desc(c) else "") + link(c) + '</CourseCertification>')
        a('</CourseCertifications>')
    else:
        a('<CourseCertifications/>')

    for sec in cv.get("custom_sections", []):  # one <Others> block per entry
        for e in sec.get("entries", []):
            a(f'<Others><Title>{x(sec["title"])}</Title><Other><Title>{x(e.get("title", ""))}</Title>' +
              date_block(e) + (f'<Description>{rich(e)}</Description>' if has_desc(e) else "") + link(e) +
              '</Other></Others>')
    a('</CandidateProfile>')

    # ---------------- rendering
    order = cv.get("order") or DEFAULT_ORDER + [s["title"] for s in cv.get("custom_sections", [])]
    customs = {s["title"] for s in cv.get("custom_sections", [])}
    a(f'<RenderingInformation><Design><Template>Template{template}</Template><Color>{x(color)}</Color>'
      f'<FontSize>{x(font)}</FontSize><Logo>{x(logo)}</Logo><PageNumbers>{"true" if page_numbers else "false"}</PageNumbers>'
      '<SectionsOrder>')
    for key in order:
        if key in customs:
            a(f'<Section><Title>{x(key)}</Title><Custom>true</Custom></Section>')
        elif key in SECTION_KEYS and cv.get(key):
            a(f'<Section><Title>{SECTION_KEYS[key]}</Title></Section>')
    a('</SectionsOrder></Design>')
    if closing:
        a('<ClosingStatement>' + f'<Statement>{x(closing.get("statement", ""))}</Statement>' +
          (f'<Place>{x(closing["place"])}</Place>' if closing.get("place") else "") +
          fdt("Date", closing.get("date")) + '</ClosingStatement>')
    a('</RenderingInformation></Candidate>')
    return "\n".join(s for s in L if s)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        sys.exit(1)
    cv = json.load(open(argv[1], encoding="utf-8"))

    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    kw = dict(font=opt("--font", "Medium"), color=opt("--color", "Default"), logo=opt("--logo", "FirstPage"),
              page_numbers="--page-numbers" in argv)
    if "--all" in argv:
        os.makedirs(argv[2], exist_ok=True)
        for t in "1234":
            path = os.path.join(argv[2], f"europass_template{t}.xml")
            open(path, "w", encoding="utf-8", newline="\n").write(build(cv, template=t, **kw))
            print("wrote", path)
    else:
        open(argv[2], "w", encoding="utf-8", newline="\n").write(build(cv, template=opt("--template", "1"), **kw))
        print("wrote", argv[2])


if __name__ == "__main__":
    main(sys.argv)
