"""Exporte les cinq rapports Markdown en Word (.docx) et en PDF, dans livrables/.

Usage, depuis la racine : python outils/exporter_rapports.py
Nécessite pandoc, LibreOffice (soffice, avec son module Python « uno ») et python-docx.

Système typographique
  Police unique Times New Roman. Titre principal 24 pt gras en capitales ; chapitre (Titre 1) 18 pt gras ;
  section (Titre 2) 16 pt gras ; sous-section (Titre 3) 14 pt gras ; texte 12 pt justifié avec césure ;
  tableaux 10 pt ; légendes et sources 10 pt.
  Pages intérieures en monochrome noir (titres, texte, tableaux à filets noirs et gris, encadrés gris).
  Page de garde aux couleurs de l'UVCI : violet #932493 et vert #14A350, avec les logos de l'UVCI et du MESRS.
  Sommaire et liens (références, DOI, dépôt GitHub) en bleu lien #0563C1, cliquables. Aucun filet sous les titres.
Chaîne : pandoc (structure et styles) -> python-docx (couverture, tableaux, encadrés, en-têtes)
         -> LibreOffice (mise à jour du sommaire, export PDF et enregistrement Word final).
"""
import os, re, subprocess, tempfile, pathlib, time, shutil
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "livrables"
FONT = "Times New Roman"
INK = NAVY = RGBColor(0, 0, 0)
MUTED = RGBColor(0x40, 0x40, 0x40)
VIOLET, VERT, LIEN = RGBColor(0x93, 0x24, 0x93), RGBColor(0x14, 0xA3, 0x50), RGBColor(0x05, 0x63, 0xC1)
LOGOS = pathlib.Path(__file__).resolve().parent / "logos"
RAPPORTS = ["TR1_extraction/rapport_TR1.md", "TR2_qualite/rapport_TR2.md",
            "TR3_robustesse/rapport_TR3.md", "TR4_ids/rapport_TR4.md", "TR5_spam/rapport_TR5.md"]


# ---------------------------------------------------------------- outils XML
def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k.replace("_", ":", 1)), str(v))
    return e


def set_font(obj, size=None, bold=None, italic=None, color=None, font=FONT):
    f = obj.font
    f.name = font
    rpr = obj.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = el("w:rFonts"); rpr.insert(0, rf)
    for a in list(rf.attrib):
        if a.endswith("Theme") or a.endswith("theme"):
            del rf.attrib[a]
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), font)
    col = rpr.find(qn("w:color"))
    if col is not None:
        for a in ("w:themeColor", "w:themeShade", "w:themeTint"):
            col.attrib.pop(qn(a), None)
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    if color is not None: f.color.rgb = color


def para_border(ppr, sides, color="147D80", sz=18, space=6, val="single"):
    for b in ppr.findall(qn("w:pBdr")):
        ppr.remove(b)
    bdr = el("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        if side in sides:
            bdr.append(el(f"w:{side}", w_val=val, w_sz=sz, w_space=space, w_color=color))
        else:
            bdr.append(el(f"w:{side}", w_val="nil"))
    ppr.append(bdr)


def shade(ppr_or_tcpr, fill):
    for s in ppr_or_tcpr.findall(qn("w:shd")):
        ppr_or_tcpr.remove(s)
    ppr_or_tcpr.append(el("w:shd", w_val="clear", w_color="auto", w_fill=fill))


# ---------------------------------------------------------------- modèle de styles
def reference_docx(path):
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    d = Document(path)
    st = d.styles
    by = {s.name.lower(): s for s in st}
    spec = {  # nom : (taille, gras, couleur, avant, après, alignement)
        "normal": (12, None, INK, 0, 6, "J"), "body text": (12, None, INK, 0, 6, "J"),
        "first paragraph": (12, None, INK, 0, 6, "J"), "compact": (12, None, INK, 0, 3, "J"),
        "heading 1": (18, True, NAVY, 24, 10, "L"), "heading 2": (16, True, NAVY, 16, 6, "L"),
        "heading 3": (14, True, INK, 12, 4, "L"), "heading 4": (12, True, INK, 10, 4, "L"),
        "toc heading": (18, True, NAVY, 0, 12, "L"), "image caption": (10, False, MUTED, 2, 10, "L"),
        "table caption": (10, False, MUTED, 2, 6, "L"), "block text": (12, None, INK, 4, 8, "L"),
        "footnote text": (10, None, INK, 0, 2, "J"),
    }
    for name, (size, bold, color, before, after, al) in spec.items():
        s = by.get(name)
        if s is None:
            continue
        set_font(s, size, bold, italic=False if name.startswith(("heading", "toc")) else None, color=color)
        pf = s.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if al == "J" else WD_ALIGN_PARAGRAPH.LEFT
        if name in ("normal", "body text", "first paragraph", "compact", "block text"):
            pf.line_spacing = 1.15; pf.widow_control = True
        if name == "body text":
            pf.first_line_indent = Cm(0.75)
        if name == "heading 3":
            s.font.italic = True
        if name.startswith("heading") or name == "toc heading":
            pf.keep_with_next = True; pf.line_spacing = 1.0
            para_border(s.element.get_or_add_pPr(), ())
    for name in ("source code", "verbatim char"):
        if name in by:
            set_font(by[name], 9.5, font="Courier New", color=INK)
            if by[name].type == WD_STYLE_TYPE.PARAGRAPH:
                by[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                shade(by[name].element.get_or_add_pPr(), "F5F5F5")
    for i in range(1, 4):
        s = by.get(f"toc {i}")
        if s is None:
            s = st.add_style(f"TOC {i}", WD_STYLE_TYPE.PARAGRAPH)
        set_font(s, 12 if i == 1 else 11, bold=(i == 1), color=LIEN)
        s.paragraph_format.left_indent = Cm(0.6 * (i - 1)); s.paragraph_format.space_after = Pt(3 if i == 1 else 1)
        s.paragraph_format.space_before = Pt(6 if i == 1 else 0)
    # Liens hypertextes : bleu lien souligné
    hl = by.get("hyperlink")
    if hl is not None:
        set_font(hl, color=LIEN); hl.font.underline = True
    # Encadré : fond gris clair, filet gauche noir
    enc = st.add_style("Encadré", WD_STYLE_TYPE.PARAGRAPH)
    enc.base_style = by["body text"]
    set_font(enc, 12, color=INK)
    pf = enc.paragraph_format
    pf.left_indent = Cm(0.35); pf.right_indent = Cm(0.35); pf.space_before = Pt(10); pf.space_after = Pt(12)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.line_spacing = 1.15
    ppr = enc.element.get_or_add_pPr()
    para_border(ppr, ("left",), color="000000", sz=24, space=8)
    shade(ppr, "F2F2F2")
    # Police par défaut du document et de tous les styles : Times New Roman
    dd = d.styles.element.find(qn("w:docDefaults"))
    if dd is not None:
        for rf in dd.iter(qn("w:rFonts")):
            for a in list(rf.attrib):
                del rf.attrib[a]
            for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rf.set(qn(a), FONT)
    for s in st:
        if s.type in (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER) and s.name.lower() not in ("source code", "verbatim char") and not s.name.endswith("Tok"):
            rf = s.element.find(qn("w:rPr") + "/" + qn("w:rFonts"))
            if rf is not None and FONT not in rf.attrib.values():
                set_font(s)
    # Langue française et césure automatique
    for s in (by["normal"],):
        rpr = s.element.get_or_add_rPr()
        rpr.append(el("w:lang", w_val="fr-FR", w_eastAsia="fr-FR", w_bidi="ar-SA"))
    d.settings.element.append(el("w:autoHyphenation", w_val="true"))
    d.save(path)


# ---------------------------------------------------------------- mise en forme du document
def fit_columns(table, total_cm=16.0, fixed=None):
    ncol = len(table.columns)
    need, floor = [0.0] * ncol, [0.0] * ncol
    for row in table.rows:
        for j, c in enumerate(row.cells[:ncol]):
            t = c.text.strip()
            need[j] = max(need[j], min(len(t), 70))
            floor[j] = max(floor[j], max((len(w) for w in t.split(" ")), default=1))
    w = [1.15 * f + 0.25 * n + 3 for n, f in zip(need, floor)]
    widths = [total_cm * x / sum(w) for x in w]
    if fixed:
        widths = [total_cm * x / sum(fixed) for x in fixed]
    else:
        minw = [0.2 * f + 0.45 for f in floor]
        for _ in range(5):
            small = [j for j in range(ncol) if widths[j] < minw[j]]
            if not small:
                break
            rest = total_cm - sum(minw[j] for j in small)
            big = sum(x for j, x in enumerate(widths) if j not in small)
            widths = [minw[j] if j in small else x * rest / big for j, x in enumerate(widths)]
    tblpr = table._tbl.tblPr
    for e in tblpr.findall(qn("w:tblW")): tblpr.remove(e)
    tblpr.append(el("w:tblW", w_w=int(total_cm * 567), w_type="dxa"))
    for j, gc in enumerate(table._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 567)))
    for row in table.rows:
        for j, c in enumerate(row.cells[:ncol]):
            c.width = Cm(widths[j])


def style_table(t, key_figures=False):
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblpr = t._tbl.tblPr
    for b in tblpr.findall(qn("w:tblBorders")): tblpr.remove(b)
    b = el("w:tblBorders")
    b.append(el("w:top", w_val="single", w_sz=8, w_color="000000"))
    b.append(el("w:bottom", w_val="single", w_sz=8, w_color="000000"))
    b.append(el("w:insideH", w_val="single", w_sz=4, w_color="A6A6A6"))
    for side in ("left", "right", "insideV"):
        b.append(el(f"w:{side}", w_val="nil"))
    tblpr.append(b)
    mar = el("w:tblCellMar")
    for side, v in (("top", 40), ("bottom", 40), ("left", 80), ("right", 80)):
        mar.append(el(f"w:{side}", w_w=v, w_type="dxa"))
    tblpr.append(mar)
    fit_columns(t, fixed=[46, 24, 30] if key_figures else None)
    for i, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(el("w:cantSplit"))
        if i == 0:
            trpr.append(el("w:tblHeader"))
        for j, c in enumerate(row.cells):
            if i == 0:
                shade(c._tc.get_or_add_tcPr(), "F2F2F2")
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.first_line_indent = Cm(0)
                if p.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY or p.alignment is None:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    if key_figures and i > 0 and j == 1:
                        set_font(r, 11, bold=True, color=NAVY)
                    else:
                        set_font(r, 10, bold=True if i == 0 else None, color=NAVY if i == 0 else None)


def new_par(doc, text="", size=12, bold=False, italic=False, color=INK, align="L", before=0, after=0, caps=False):
    p = doc.add_paragraph()
    p.alignment = {"L": WD_ALIGN_PARAGRAPH.LEFT, "C": WD_ALIGN_PARAGRAPH.CENTER, "R": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.0
    if text:
        r = p.add_run(text.upper() if caps else text)
        set_font(r, size, bold, italic, color)
    return p


def page_break_par(doc):
    p = doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
    p.paragraph_format.space_after = Pt(0)
    return p


def field_run(p, instr, size=9, color=MUTED):
    for kind, text in (("begin", None), (None, instr), ("separate", None), (None, "1"), ("end", None)):
        r = p.add_run()
        if kind:
            r._r.append(el("w:fldChar", w_fldCharType=kind))
        elif text == instr:
            t = el("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = f" {instr} "; r._r.append(t)
        else:
            r.text = text
        set_font(r, size, color=color)


def legende(p, etiquette, reste, centre=True):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centre else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(etiquette + " "); set_font(r, 11, True, color=INK)
    r = p.add_run(reste); set_font(r, 11, False, color=INK)


def lien_hypertexte(p, url, texte, size=11):
    rid = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = el("w:hyperlink"); h.set(qn("r:id"), rid)
    r = el("w:r"); rpr = el("w:rPr")
    rpr.append(el("w:rFonts", w_ascii=FONT, w_hAnsi=FONT, w_cs=FONT))
    rpr.append(el("w:color", w_val="0563C1")); rpr.append(el("w:sz", w_val=int(size * 2))); rpr.append(el("w:u", w_val="single"))
    r.append(rpr); t = el("w:t"); t.text = texte; r.append(t); h.append(r); p._p.append(h)


def build(docx_path, meta):
    d = Document(docx_path)
    body = d.element.body
    first = body[0]
    # Couverture au format des rapports UVCI : bloc ministère et université à gauche,
    # bloc République à droite, intitulé violet, thème vert, titre encadré, auteur, promotion.
    cover = []
    t = d.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblpr = t._tbl.tblPr
    b = el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b.append(el(f"w:{side}", w_val="nil"))
    tblpr.append(b); tblpr.append(el("w:tblLayout", w_type="fixed"))
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(8.0 * 567)))
    g, dr = t.rows[0].cells
    g.width = dr.width = Cm(8.0)
    p = g.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Ministère de l'Enseignement supérieur"); set_font(r, 10.5, color=INK); r.add_break()
    r = p.add_run("et de la Recherche scientifique"); set_font(r, 10.5, color=INK)
    para_border(p._p.get_or_add_pPr(), ("bottom",), color="000000", sz=6, space=3)
    p = g.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(4)
    for morceau, gras in (("U", True), ("niversité ", False), ("V", True), ("irtuelle de ", False), ("C", True), ("ôte d'", False), ("I", True), ("voire", False)):
        r = p.add_run(morceau); set_font(r, 10.5, bold=gras, color=INK)
    p = g.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(LOGOS / "uvci_rogne.png"), width=Cm(3.6))
    p = dr.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(4)
    r = p.add_run("RÉPUBLIQUE DE CÔTE D'IVOIRE"); set_font(r, 11, True, color=INK)
    p = dr.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(str(LOGOS / "armoiries.png"), height=Cm(2.4))
    p = dr.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Union - Discipline - Travail"); set_font(r, 10.5, True, color=INK)
    cover.append(t)
    cover.append(new_par(d, "", before=40))
    cover.append(new_par(d, meta["serie"], 16, True, color=VIOLET, align="C", after=24, caps=True))
    cover.append(new_par(d, "THÈME", 16, True, color=VERT, align="L", after=10))
    cadre = new_par(d, meta["title"], 24, True, color=VIOLET, align="C", after=0, caps=True)
    para_border(cadre._p.get_or_add_pPr(), ("top", "left", "bottom", "right"), color="932493", sz=18, space=12)
    cadre.paragraph_format.left_indent = Cm(0.4); cadre.paragraph_format.right_indent = Cm(0.4)
    cover.append(cadre)
    cover.append(new_par(d, meta["subtitle"], 13, italic=True, color=VERT, align="C", before=14, after=0))
    cover.append(new_par(d, "", before=40))
    for k, v in (("Réalisé par", meta["author"]), ("Spécialité", meta["formation"].replace("Master II ", "")),
                 ("Enseignant", meta["encadrant"])):
        p = new_par(d, "", after=10)
        p.paragraph_format.left_indent = Cm(1.2)
        r = p.add_run(f"{k} : "); set_font(r, 14, True, color=INK)
        r = p.add_run(v); set_font(r, 14, True, color=INK)
        cover.append(p)
    cover.append(new_par(d, "", before=70))
    cover.append(new_par(d, "MASTER II UVCI 2026-2027", 14, True, color=INK, align="C", after=6))
    pd = new_par(d, "", 10, align="C")
    r = pd.add_run("Dépôt du code : "); set_font(r, 10, color=MUTED)
    lien_hypertexte(pd, meta["depot"], meta["depot"].replace("https://", ""), 10)
    cover.append(pd)
    cover.append(page_break_par(d))
    for p in cover:
        first.addprevious(p._tbl if hasattr(p, "_tbl") else p._p)
    # Saut de page après le sommaire
    sdt = body.find(qn("w:sdt"))
    if sdt is not None:
        pb = page_break_par(d); sdt.addnext(pb._p)
    # Mise en page, en-tête et pied
    for s in d.sections:
        s.page_height, s.page_width = Cm(29.7), Cm(21.0)
        s.top_margin = s.bottom_margin = Cm(2.3); s.left_margin = Cm(2.5); s.right_margin = Cm(2.5)
        s.header_distance = s.footer_distance = Cm(1.1)
        s.different_first_page_header_footer = True
        hp = s.header.paragraphs[0]; hp.text = ""; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(f"{meta['serie']} · {meta['title']}"); set_font(r, 9, italic=True, color=MUTED)
        para_border(hp._p.get_or_add_pPr(), ("bottom",), color="A6A6A6", sz=4, space=4)
        fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run(f"{meta['author']} · UVCI · page "); set_font(r, 9, color=MUTED)
        field_run(fp, "PAGE")
        r = fp.add_run(" sur "); set_font(r, 9, color=MUTED)
        field_run(fp, "NUMPAGES")
    # Tableaux
    for t in d.tables[1:]:
        key = t.rows[0].cells[0].text.strip() == "Indicateur"
        style_table(t, key_figures=key)
    # Paragraphes particuliers
    biblio = False
    for p in d.paragraphs:
        txt = p.text.strip()
        has_img = bool(p._p.findall(".//" + qn("w:drawing")))
        if p.style.name.lower() == "source code":
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        m = re.match(r"^(Tableau \d+\.)\s*(.*)$", txt)
        if m:
            legende(p, m.group(1), m.group(2), centre=True)
            p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(4)
        elif re.match(r"^(Chiffres clés|Sigles et abréviations)$", txt):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(4)
            for r in p.runs: set_font(r, 11, True, color=INK)
        elif re.match(r"^Figure \d+\.", txt):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if len(txt) < 110 else WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Cm(0)
            for r in p.runs: set_font(r, 10.5, color=INK)
            p.paragraph_format.space_after = Pt(10)
        elif biblio and re.match(r"^\[\d+\] ", txt):
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf = p.paragraph_format; pf.left_indent = Cm(0.9); pf.first_line_indent = Cm(-0.9)
            pf.space_after = Pt(4); pf.line_spacing = 1.0
            for r in p.runs: set_font(r, 11)
        if p.style.name.lower() == "heading 1":
            biblio = txt == "Références"
        if p.style.name.lower() == "encadré" or p._p.getparent().tag == qn("w:tc"):
            p.paragraph_format.first_line_indent = Cm(0)
        elif re.match(r"^\*?Sources? ?:|^Toutes les valeurs|^La colonne « Fondement »", txt) or (p.runs and all(r.italic for r in p.runs if r.text.strip()) and txt.startswith(("Source", "Toutes", "La colonne"))):
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs: set_font(r, 9.5, color=MUTED)
            p.paragraph_format.space_after = Pt(10); p.paragraph_format.first_line_indent = Cm(0)
        if has_img:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(8)
            for shp in p._p.findall(".//" + qn("wp:extent")):
                cx, cy = int(shp.get("cx")), int(shp.get("cy"))
                maxw = int(Cm(15.5))
                if cx > maxw:
                    shp.set("cx", str(maxw)); shp.set("cy", str(int(cy * maxw / cx)))
                    for e in p._p.findall(".//" + qn("a:ext")):
                        e.set("cx", str(maxw)); e.set("cy", str(int(cy * maxw / cx)))
    d.core_properties.title = meta["title"]; d.core_properties.author = meta["author"]
    d.core_properties.subject = meta["serie"]; d.core_properties.language = "fr-FR"
    d.save(docx_path)


# ---------------------------------------------------------------- LibreOffice
def libreoffice_finalize(docx_in, pdf_out, docx_out):
    import uno
    from com.sun.star.beans import PropertyValue
    def prop(n, v):
        p = PropertyValue(); p.Name = n; p.Value = v; return p
    port = 2083
    proc = subprocess.Popen(["soffice", "--headless", "--invisible", "--nologo", "--norestore",
                             f"--accept=socket,host=127.0.0.1,port={port};urp;"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ctx = None
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        for _ in range(60):
            try:
                ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"); break
            except Exception:
                time.sleep(0.5)
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(str(docx_in)), "_blank", 0, (prop("Hidden", True),))
        for _ in range(2):
            idx = doc.getDocumentIndexes()
            for i in range(idx.getCount()):
                idx.getByIndex(i).update()
            doc.refresh()
        doc.storeToURL(uno.systemPathToFileUrl(str(pdf_out)),
                       (prop("FilterName", "writer_pdf_Export"),))
        doc.storeToURL(uno.systemPathToFileUrl(str(docx_out)), (prop("FilterName", "MS Word 2007 XML"),))
        doc.close(True)
    finally:
        proc.terminate(); proc.wait(timeout=30)


def read_meta(text):
    y = re.match(r"^---\n(.*?)\n---\n", text, flags=re.S).group(1)
    return {k: v.strip().strip('"') for k, v in (l.split(":", 1) for l in y.splitlines() if ":" in l)}


def lier_urls(t):
    out, code = [], False
    for line in t.split("\n"):
        if line.startswith("```"):
            code = not code
        if not code:
            line = re.sub(r"(?<![<(`/])(https?://[^\s<>|`)]+?)([.,;]?)(?=\s|$|\|)", r"<\1>\2", line)
        out.append(line)
    return "\n".join(out)


def prepare_md(text):
    t = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    t = lier_urls(t)
    t = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", t)
    t = re.sub(r"(?<=\d) (?=(%|Mo|Ko|Go|ms|s\b|cm|flux|trames|octets|messages|SMS))", "\u00a0", t)
    t = re.sub(r" ([:;!?»])", "\u00a0\\1", t)
    t = re.sub(r"« ", "«\u00a0", t)
    return t


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        ref = tmp / "reference.docx"; reference_docx(ref)
        for rel in RAPPORTS:
            src = ROOT / rel
            text = src.read_text(encoding="utf-8")
            meta = read_meta(text)
            md = tmp / src.name; md.write_text(prepare_md(text), encoding="utf-8")
            name = src.stem.replace("rapport_", "Rapport_") + "_Gnazou"
            mid = tmp / f"{name}.docx"
            subprocess.run(["pandoc", str(md), "-f", "markdown+pipe_tables+fenced_divs-implicit_figures",
                            "-o", str(mid), f"--reference-doc={ref}", f"--resource-path={src.parent}",
                            "--toc", "--toc-depth=2", "-M", "toc-title=Sommaire", "-M", "lang=fr-FR"], check=True)
            build(mid, meta)
            libreoffice_finalize(mid, OUT / f"{name}.pdf", OUT / f"{name}.docx")
            print("ok", name)


if __name__ == "__main__":
    main()
