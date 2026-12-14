"""Read Europass XML (or a Europass PDF with the XML embedded) back into canonical CV JSON.

Uses:
  - start from an applicant's existing Europass PDF/XML instead of a free-form CV;
  - round-trip check: after the applicant imports our XML and downloads the site's PDF,
    compare the two with compare_cv.py to prove nothing was dropped.

Usage: python xml_to_json.py INPUT.(xml|pdf) OUT.json
"""
import json
import re
import sys
import html
import xml.etree.ElementTree as ET
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_xml import SECTION_KEYS  # noqa: E402

NS = {"e": "http://www.europass.eu/1.0", "oa": "http://www.openapplications.org/oagis/9",
      "eures": "http://www.europass_eures.eu/1.0", "hr": "http://www.hr-xml.org/3"}


def load_xml_text(path):
    data = open(path, "rb").read()
    if data[:5] == b"%PDF-":
        # Europass PDFs store the XML as an embedded file; try pypdf first, then raw scan.
        try:
            from pypdf import PdfReader
            r = PdfReader(path)
            for name, blobs in (r.attachments or {}).items():
                for b in blobs:
                    if b"<Candidate" in b:
                        return b.decode("utf-8")
        except Exception:
            pass
        m = re.search(rb"<Candidate[\s\S]*?</Candidate>", data)
        if not m:
            raise SystemExit("No Europass XML found in this PDF")
        return m.group(0).decode("utf-8")
    return data.decode("utf-8")


def t(el, path):
    f = el.find(path, NS) if el is not None else None
    return f.text.strip() if f is not None and f.text else None


def desc(el, path):
    """Quill HTML -> {'bullets': [...], 'text': '...'}"""
    raw = t(el, path)
    if not raw:
        return {}
    h = html.unescape(raw) if "&lt;" in raw else raw
    bullets = [re.sub(r"<[^>]+>", "", li).strip() for li in re.findall(r"<li[^>]*>(.*?)</li>", h, re.S)]
    rest = re.sub(r"<ol>.*?</ol>|<ul>.*?</ul>", "", h, flags=re.S)
    text = "\n".join(p.strip() for p in re.sub(r"<[^>]+>", "\n", rest).split("\n") if p.strip())
    out = {}
    if bullets:
        out["bullets"] = [html.unescape(b) for b in bullets]
    if text:
        out["text"] = html.unescape(text)
    return out


def dates(el, start="e:StartDate/hr:FormattedDateTime", end="e:EndDate/hr:FormattedDateTime", ongoing="e:Ongoing"):
    s, e, o = t(el, start), t(el, end), t(el, ongoing)
    d = {}
    if s:
        d["start"] = s
    if o == "true":
        d["end"] = "present"
    elif e:
        d["end"] = e
    return d  # no end and not ongoing = one-off event


def clean(d):
    return {k: v for k, v in d.items() if v not in (None, "", [], {})} if isinstance(d, dict) else d


def convert(xml_text):
    root = ET.fromstring(xml_text)
    cv = {}
    per = root.find("e:CandidatePerson", NS)
    p = {"first_name": t(per, "e:PersonName/oa:GivenName"), "last_name": t(per, "e:PersonName/hr:FamilyName"),
         "websites": []}
    for c in per.findall("e:Communication", NS):
        ch, uri = t(c, "e:ChannelCode"), t(c, "oa:URI")
        if ch == "Email":
            p["email"] = uri
        elif ch == "Web":
            p["websites"].append(uri)
        elif ch == "Social Media" and t(c, "e:UseCode") == "linkedin":
            p["linkedin"] = uri
        elif ch == "Telephone":
            p["phone"], p["phone_country_dialing"] = t(c, "oa:DialNumber"), t(c, "e:CountryDialing")
            p["country_code"] = t(c, "e:CountryCode")
        elif c.find("e:Address", NS) is not None:
            ad = c.find("e:Address", NS)
            p["address"] = clean({"line": t(ad, "oa:AddressLine"), "city": t(ad, "oa:CityName"),
                                  "postcode": t(ad, "oa:PostalCode"), "country_code": t(ad, "e:CountryCode")})
    cv["person"] = clean(p)
    cv["mother_tongues"] = [m.text for m in per.findall("e:PrimaryLanguageCode", NS) if m.text]

    pr = root.find("e:CandidateProfile", NS)
    about = desc(pr, "hr:ExecutiveSummary")
    if about:
        cv["about"] = about.get("text") or "\n".join(about.get("bullets", []))

    cv["work"] = []
    for eh in pr.findall("e:EmploymentHistory/e:EmployerHistory", NS):
        for ph in eh.findall("e:PositionHistory", NS):
            per_ = ph.find("eures:EmploymentPeriod", NS)
            cur = t(per_, "hr:CurrentIndicator") == "true"
            cv["work"].append(clean({
                "title": t(ph, "e:PositionTitle"), "employer": t(eh, "hr:OrganizationName"),
                "city": t(ph, "e:City") or t(eh, "e:OrganizationContact/e:Communication/e:Address/oa:CityName"),
                "country_code": t(ph, "e:Country"),
                "start": t(per_, "eures:StartDate/hr:FormattedDateTime"),
                "end": "present" if cur else t(per_, "eures:EndDate/hr:FormattedDateTime"),
                **desc(ph, "oa:Description")}))

    cv["education"] = []
    for ed in pr.findall("e:EducationHistory/e:EducationOrganizationAttendance", NS):
        deg = ed.find("e:EducationDegree", NS)
        web = None
        for c in ed.findall("e:OrganizationContact/e:Communication", NS):
            if t(c, "e:ChannelCode") == "Web":
                web = t(c, "oa:URI")
        cv["education"].append(clean({
            "degree": t(deg, "hr:DegreeName"), "organisation": t(ed, "hr:OrganizationName"),
            "city": t(ed, "e:OrganizationContact/e:Communication/e:Address/oa:CityName"),
            "country_code": t(ed, "e:OrganizationContact/e:Communication/e:Address/e:CountryCode"),
            "website": web, "eqf": t(ed, "e:EducationLevelCode"),
            **dates(ed.find("e:AttendancePeriod", NS)),
            "grade": t(deg, "e:FinalGrade/hr:ScoreText"), "thesis": t(deg, "e:Thesis"),
            **desc(deg, "e:OccupationalSkillsCovered"), "link": t(ed, "e:Link")}))

    cv["driving_licences"] = [l.text for l in pr.findall("eures:Licenses/eures:License/hr:LicenseTypeCode", NS)]
    cv["honours"] = [clean({"title": t(c, "hr:CertificationName"),
                            "date": t(c, "eures:FirstIssuedDate/hr:FormattedDateTime"),
                            "issuer": t(c, "eures:IssuingAuthority/oa:Name"), **desc(c, "oa:Description"),
                            "link": t(c, "e:Link")})
                     for c in pr.findall("e:Certifications/e:Certification", NS)]
    cv["publications"] = [clean({k.lower(): t(u, f"e:{k}") for k in
                                 ("Title", "Year", "Reference", "Authors", "Journal", "Publisher", "Volume")})
                          for u in pr.findall("e:PublicationHistory/e:Publication", NS)]

    cv["languages"] = []
    for pc in pr.findall("e:PersonQualifications/e:PersonCompetency", NS):
        l = {"code": t(pc, "e:CompetencyID")}
        for dim in pc.findall("eures:CompetencyDimension", NS):
            code = t(dim, "hr:CompetencyDimensionTypeCode") or ""
            key = {"CEF-Understanding-Listening": "listening", "CEF-Understanding-Reading": "reading",
                   "CEF-Speaking-Interaction": "spoken_interaction", "CEF-Speaking-Production": "spoken_production",
                   "CEF-Writing-Production": "writing"}.get(code)
            if key:
                l[key] = t(dim, "eures:Score/hr:ScoreText")
        cv["languages"].append(clean(l))

    cv["recommendations"] = [clean({"name": t(r, "eures:PersonName/oa:GivenName"), "role": t(r, "e:Role"),
                                    "email": t(r, "e:Communication/oa:URI"), **desc(r, "hr:Comment"),
                                    "link": t(r, "e:Link")})
                             for r in pr.findall("e:EmploymentReferences/e:Referee", NS)]
    cv["hobbies"] = [clean({"title": t(h, "e:Title"), **desc(h, "e:Description"), "link": t(h, "e:Link")})
                     for h in pr.findall("e:HobbiesAndInterests/e:HobbyOrInterest", NS)]

    def acts(path, sub=None):
        out = []
        for el in pr.findall(path, NS):
            a_ = el.find(sub, NS) if sub else el
            out.append(clean({"title": t(a_, "e:Title"), **dates(a_.find("e:Date", NS)),
                              "location": t(el, "e:Location"), **desc(a_, "e:Description"),
                              "link": t(a_, "e:Link")}))
        return out
    cv["creative_works"] = acts("e:CreativeWorks/e:CreativeWork")
    cv["projects"] = acts("e:Projects/e:Project")
    cv["social_political"] = acts("e:SocialAndPoliticalActivities/e:SocialAndPoliticalActivity", "e:Activity")
    cv["skills"] = [s.text for s in pr.findall("e:Skills/e:PersonCompetency/hr:CompetencyName", NS)]
    cv["memberships"] = acts("e:NetworksAndMemberships/e:NetworkAndMembership", "e:Activity")
    cv["conferences"] = acts("e:ConferencesAndSeminars/e:ConferenceAndSeminar")
    cv["volunteering"] = acts("e:VoluntaryWorks/e:VoluntaryWork")
    cv["certifications"] = [clean({"title": t(c, "e:Title"),
                                   "date": t(c, "eures:FirstIssuedDate/hr:FormattedDateTime"),
                                   "mode": t(c, "e:ModeOfLearning"), **desc(c, "oa:Description"),
                                   "link": t(c, "e:Link")})
                            for c in pr.findall("e:CourseCertifications/e:CourseCertification", NS)]
    customs = {}
    for o in pr.findall("e:Others", NS):
        title = t(o, "e:Title")
        for ot in o.findall("e:Other", NS):
            customs.setdefault(title, []).append(clean({"title": t(ot, "e:Title"), **dates(ot.find("e:Date", NS)),
                                                        **desc(ot, "e:Description"), "link": t(ot, "e:Link")}))
    cv["custom_sections"] = [{"title": k, "entries": v} for k, v in customs.items()]

    des = root.find("e:RenderingInformation/e:Design", NS)
    if des is not None:
        cv["_design"] = clean({"template": t(des, "e:Template"), "color": t(des, "e:Color"),
                               "font": t(des, "e:FontSize"), "logo": t(des, "e:Logo"),
                               "page_numbers": t(des, "e:PageNumbers")})
        back = {v: k for k, v in SECTION_KEYS.items()}
        order = []
        for s in des.findall("e:SectionsOrder/e:Section", NS):
            title = t(s, "e:Title")
            order.append(title if t(s, "e:Custom") == "true" else back.get(title, title))
        if order:
            cv["order"] = order
    return {k: v for k, v in cv.items() if v not in (None, [], {})}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    cv = convert(load_xml_text(sys.argv[1]))
    json.dump(cv, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("wrote", sys.argv[2], "| sections:", ", ".join(f"{k}={len(v)}" for k, v in cv.items() if isinstance(v, list)))
