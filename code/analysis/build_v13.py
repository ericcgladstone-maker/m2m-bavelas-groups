"""Build V13.docx from V12.docx.

Changes:
  1. Delete old Table 1 (Hypothesis Summary) + caption.
  2. Renumber old Table 2 (Conditions) → new Table 1.
  3. Delete old Table 3 (Simulation Results) + caption + sub-caption + note.
  4. Insert Figure 1 (4-panel heatmap) + caption where Table 3 was.
  5. Replace old Table 4 (Hypothesis Outcomes) content with merged Hypotheses-and-
     Outcomes table; rename caption to "Table 2. Hypotheses and Outcomes".
  6. Update body prose references P#46, P#126, P#151.
  7. Append Supplementary Materials section with Table S1 = old Table 3 content.

All numerical content carried verbatim from V12. No new findings invented.
"""
import shutil
import zipfile
import copy
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path("/Users/ericgladstone/My Drive (eric.c.gladstone@gmail.com)/Projects/Paper M2M Bavelas Groups ")
SRC = ROOT / "manuscript" / "M2M Bavelas Groups V12.docx"
DST = ROOT / "manuscript" / "M2M Bavelas Groups V13.docx"
FIG = ROOT / "analysis" / "figure1_option_C_4panel.png"

# Register namespaces so output round-trips cleanly
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"

ET.register_namespace("w", W_NS)
ET.register_namespace("r", R_NS)
ET.register_namespace("a", A_NS)
ET.register_namespace("pic", PIC_NS)
ET.register_namespace("wp", WP_NS)
# Other namespaces present in the docx — register them so the round-trip preserves prefixes
EXTRA_NS = {
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "o": "urn:schemas-microsoft-com:office:office",
    "v": "urn:schemas-microsoft-com:vml",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "wne": "http://schemas.microsoft.com/office/word/2006/wordml",
    "w10": "urn:schemas-microsoft-com:office:word",
    "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
    "wpg": "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup",
    "wpi": "http://schemas.microsoft.com/office/word/2010/wordprocessingInk",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
}
for prefix, uri in EXTRA_NS.items():
    ET.register_namespace(prefix, uri)

W = "{" + W_NS + "}"
R = "{" + R_NS + "}"
NS = {"w": W_NS, "r": R_NS}


def para_text(p):
    return "".join(t.text or "" for t in p.iter(f"{W}t"))


def make_paragraph(text, style=None, bold=False, italic=False, font_size_half_pts=None,
                   alignment=None, font="Times New Roman"):
    """Build a paragraph element with given text and minimal styling."""
    p = ET.Element(f"{W}p")
    pPr = ET.SubElement(p, f"{W}pPr")
    if style:
        pStyle = ET.SubElement(pPr, f"{W}pStyle")
        pStyle.set(f"{W}val", style)
    if alignment:
        jc = ET.SubElement(pPr, f"{W}jc")
        jc.set(f"{W}val", alignment)
    rPr_para = ET.SubElement(pPr, f"{W}rPr")
    rFonts_para = ET.SubElement(rPr_para, f"{W}rFonts")
    rFonts_para.set(f"{W}ascii", font)
    rFonts_para.set(f"{W}hAnsi", font)
    rFonts_para.set(f"{W}cs", font)
    if font_size_half_pts is not None:
        sz = ET.SubElement(rPr_para, f"{W}sz")
        sz.set(f"{W}val", str(font_size_half_pts))
        szCs = ET.SubElement(rPr_para, f"{W}szCs")
        szCs.set(f"{W}val", str(font_size_half_pts))
    r = ET.SubElement(p, f"{W}r")
    rPr = ET.SubElement(r, f"{W}rPr")
    rFonts = ET.SubElement(rPr, f"{W}rFonts")
    rFonts.set(f"{W}ascii", font)
    rFonts.set(f"{W}hAnsi", font)
    rFonts.set(f"{W}cs", font)
    if bold:
        ET.SubElement(rPr, f"{W}b")
    if italic:
        ET.SubElement(rPr, f"{W}i")
    if font_size_half_pts is not None:
        sz_r = ET.SubElement(rPr, f"{W}sz")
        sz_r.set(f"{W}val", str(font_size_half_pts))
        szCs_r = ET.SubElement(rPr, f"{W}szCs")
        szCs_r.set(f"{W}val", str(font_size_half_pts))
    t = ET.SubElement(r, f"{W}t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return p


def make_table_row(cells, bold=False, header=False, font_size_half_pts=18):
    """Build a w:tr element with cells = list of strings."""
    tr = ET.Element(f"{W}tr")
    if header:
        trPr = ET.SubElement(tr, f"{W}trPr")
        ET.SubElement(trPr, f"{W}tblHeader")
    for cell_text in cells:
        tc = ET.SubElement(tr, f"{W}tc")
        tcPr = ET.SubElement(tc, f"{W}tcPr")
        # Light cell margins
        tcMar = ET.SubElement(tcPr, f"{W}tcMar")
        for side in ("top", "bottom", "left", "right"):
            m = ET.SubElement(tcMar, f"{W}{side}")
            m.set(f"{W}w", "60")
            m.set(f"{W}type", "dxa")
        p = make_paragraph(cell_text, bold=(bold or header),
                           font_size_half_pts=font_size_half_pts)
        tc.append(p)
        # If make_paragraph already added the paragraph, we need to remove our duplicate
        # add — but make_paragraph returned the element; tc.append above is the only add.
    # The above appends p twice via make_paragraph + tc.append — actually no, we built p
    # and only appended once via tc.append(p). Good.
    return tr


def fix_make_table_row(cells, bold=False, header=False, font_size_half_pts=18):
    """Same as make_table_row, but appends paragraph correctly."""
    tr = ET.Element(f"{W}tr")
    if header:
        trPr = ET.SubElement(tr, f"{W}trPr")
        ET.SubElement(trPr, f"{W}tblHeader")
    for cell_text in cells:
        tc = ET.SubElement(tr, f"{W}tc")
        tcPr = ET.SubElement(tc, f"{W}tcPr")
        tcMar = ET.SubElement(tcPr, f"{W}tcMar")
        for side in ("top", "bottom", "left", "right"):
            m = ET.SubElement(tcMar, f"{W}{side}")
            m.set(f"{W}w", "60")
            m.set(f"{W}type", "dxa")
        p = make_paragraph(cell_text, bold=(bold or header),
                           font_size_half_pts=font_size_half_pts)
        tc.append(p)
    return tr


def make_table(rows_data, col_widths_pct=None, header_row=True):
    """Build a w:tbl element."""
    tbl = ET.Element(f"{W}tbl")
    tblPr = ET.SubElement(tbl, f"{W}tblPr")
    # Width 100% of page
    tblW = ET.SubElement(tblPr, f"{W}tblW")
    tblW.set(f"{W}w", "5000")
    tblW.set(f"{W}type", "pct")
    # Borders
    tblBorders = ET.SubElement(tblPr, f"{W}tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = ET.SubElement(tblBorders, f"{W}{side}")
        b.set(f"{W}val", "single")
        b.set(f"{W}sz", "4")
        b.set(f"{W}space", "0")
        b.set(f"{W}color", "999999")
    # tblLook
    tblLook = ET.SubElement(tblPr, f"{W}tblLook")
    tblLook.set(f"{W}val", "04A0")
    # Grid
    tblGrid = ET.SubElement(tbl, f"{W}tblGrid")
    n_cols = len(rows_data[0])
    if col_widths_pct is None:
        col_widths_pct = [100 / n_cols] * n_cols
    for w in col_widths_pct:
        gridCol = ET.SubElement(tblGrid, f"{W}gridCol")
        gridCol.set(f"{W}w", str(int(w * 100)))  # arbitrary dxa proxy
    for i, row in enumerate(rows_data):
        tr = fix_make_table_row(row, header=(header_row and i == 0))
        tbl.append(tr)
    return tbl


def make_drawing(rel_id, cx_emu, cy_emu, name="Figure 1"):
    """Build an inline drawing element to embed an image.
    cx, cy are dimensions in EMU (1 inch = 914400 EMU)."""
    drawing_xml = f"""<w:drawing xmlns:w="{W_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}" xmlns:r="{R_NS}">
  <wp:inline distT="0" distB="0" distL="0" distR="0">
    <wp:extent cx="{cx_emu}" cy="{cy_emu}"/>
    <wp:effectExtent l="0" t="0" r="0" b="0"/>
    <wp:docPr id="1" name="{name}"/>
    <wp:cNvGraphicFramePr>
      <a:graphicFrameLocks xmlns:a="{A_NS}" noChangeAspect="1"/>
    </wp:cNvGraphicFramePr>
    <a:graphic xmlns:a="{A_NS}">
      <a:graphicData uri="{PIC_NS}">
        <pic:pic xmlns:pic="{PIC_NS}">
          <pic:nvPicPr>
            <pic:cNvPr id="1" name="{name}"/>
            <pic:cNvPicPr/>
          </pic:nvPicPr>
          <pic:blipFill>
            <a:blip r:embed="{rel_id}"/>
            <a:stretch>
              <a:fillRect/>
            </a:stretch>
          </pic:blipFill>
          <pic:spPr>
            <a:xfrm>
              <a:off x="0" y="0"/>
              <a:ext cx="{cx_emu}" cy="{cy_emu}"/>
            </a:xfrm>
            <a:prstGeom prst="rect">
              <a:avLst/>
            </a:prstGeom>
          </pic:spPr>
        </pic:pic>
      </a:graphicData>
    </a:graphic>
  </wp:inline>
</w:drawing>"""
    return ET.fromstring(drawing_xml)


def make_figure_paragraph(rel_id, cx_emu, cy_emu):
    """Wrap drawing in a centered paragraph."""
    p = ET.Element(f"{W}p")
    pPr = ET.SubElement(p, f"{W}pPr")
    jc = ET.SubElement(pPr, f"{W}jc")
    jc.set(f"{W}val", "center")
    r = ET.SubElement(p, f"{W}r")
    drawing = make_drawing(rel_id, cx_emu, cy_emu)
    r.append(drawing)
    return p


# -------------------- Build sequence --------------------

# 1. Copy V12 to V13
shutil.copyfile(SRC, DST)
print(f"Copied V12 → V13")

# 2. Open V13 zip, edit document.xml + relationships + add image
with zipfile.ZipFile(DST, "r") as zin:
    name_to_data = {n: zin.read(n) for n in zin.namelist()}

# Parse document.xml
doc_xml = name_to_data["word/document.xml"].decode("utf-8")
# Strip BOM if present
if doc_xml.startswith("﻿"):
    doc_xml = doc_xml[1:]

root = ET.fromstring(doc_xml)
body = root.find(f"{W}body")

# Walk children with index so we can do positional edits
children = list(body)
print(f"Body has {len(children)} child elements")

# Find paragraph indexes for our targets by scanning text
para_idx_map = {}  # body-relative para index → child element index
para_counter = 0
for ci, child in enumerate(children):
    if child.tag == f"{W}p":
        para_idx_map[para_counter] = ci
        para_counter += 1
print(f"Total paragraphs: {para_counter}")

def find_table_after_para(para_n):
    """Find the index of the first w:tbl element after paragraph index para_n."""
    start = para_idx_map[para_n] + 1
    for ci in range(start, len(children)):
        if children[ci].tag == f"{W}tbl":
            return ci
    return None

# --- Edit P#46: Table 2 in the Methods → Table 1 in the Methods ---
p46 = children[para_idx_map[46]]
for t in p46.iter(f"{W}t"):
    if t.text and "Table 2 in the Methods" in t.text:
        t.text = t.text.replace("Table 2 in the Methods", "Table 1 in the Methods")
        print("EDITED P#46: Table 2 in the Methods → Table 1 in the Methods")

# --- Edit P#73: rename Table 2 caption → Table 1 ---
p73 = children[para_idx_map[73]]
for t in p73.iter(f"{W}t"):
    if t.text and "Table 2." in t.text:
        t.text = t.text.replace("Table 2.", "Table 1.")
        print("EDITED P#73 caption: Table 2. → Table 1.")

# --- Edit P#126: "Detailed values available in Table 4" → Supp Table S1 pointer ---
p126 = children[para_idx_map[126]]
# Need to find the run with the "Detailed values available in Table 4." sentence and replace it
found_p126 = False
for t in p126.iter(f"{W}t"):
    if t.text and "Detailed values available in Table 4" in t.text:
        t.text = t.text.replace(
            "Detailed values available in Table 4.",
            "Detailed per-cell statistics including standard deviations, communication rounds, and the saturation index are reported in Supplementary Table S1."
        )
        print("EDITED P#126: stale Table 4 ref → Supplementary Table S1 pointer")
        found_p126 = True
        break
if not found_p126:
    # Try concatenated text — the phrase may span multiple runs
    full = para_text(p126)
    if "Detailed values available in Table 4" in full:
        # Replace by clearing all runs then writing one new run
        for r in list(p126.findall(f"{W}r")):
            p126.remove(r)
        # Build new content as a single run preserving the prior paragraph text
        new_full = full.replace(
            "Detailed values available in Table 4.",
            "Detailed per-cell statistics including standard deviations, communication rounds, and the saturation index are reported in Supplementary Table S1."
        )
        new_r = ET.SubElement(p126, f"{W}r")
        rPr = ET.SubElement(new_r, f"{W}rPr")
        rFonts = ET.SubElement(rPr, f"{W}rFonts")
        rFonts.set(f"{W}ascii", "Times New Roman")
        rFonts.set(f"{W}hAnsi", "Times New Roman")
        rFonts.set(f"{W}cs", "Times New Roman")
        new_t = ET.SubElement(new_r, f"{W}t")
        new_t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        new_t.text = new_full
        print("EDITED P#126 (multi-run): rebuilt paragraph with Supp Table S1 pointer")

# --- Edit P#151: Table 4 presents → Table 2 presents (slightly expanded wording) ---
p151 = children[para_idx_map[151]]
for t in p151.iter(f"{W}t"):
    if t.text and "Table 4 presents" in t.text:
        t.text = t.text.replace(
            "Table 4 presents the hypothesis-by-hypothesis summary.",
            "Table 2 presents the hypothesis-by-hypothesis summary, integrating each prediction with its observed test statistic and inferential conclusion."
        )
        print("EDITED P#151: Table 4 presents → Table 2 presents")

# --- Edit P#152 caption: Table 4. Hypothesis Outcomes → Table 2. Hypotheses and Outcomes ---
p152 = children[para_idx_map[152]]
for t in p152.iter(f"{W}t"):
    if t.text and "Table 4. Hypothesis Outcomes" in t.text:
        t.text = t.text.replace("Table 4. Hypothesis Outcomes",
                                "Table 2. Hypotheses and Outcomes")
        print("EDITED P#152 caption: Table 4. Hypothesis Outcomes → Table 2. Hypotheses and Outcomes")

# --- Replace old Table 4 (after P#152) with merged table ---
old_t4_idx = find_table_after_para(152)
print(f"Old Table 4 at child index {old_t4_idx}")

merged_rows = [
    ["#", "Cluster", "Prediction", "Key Statistic", "Conclusion"],
    ["H1", "Topology/Task",
     "Centralized topologies show greater communication efficiency on simple tasks",
     "Tokens: d = 2.81, p < 0.001",
     "Confirmed"],
    ["H2", "Topology/Task",
     "Structural fit moderates performance: hierarchical aggregation for simple tasks, centralized synthesis for complex",
     "Simple: LPM DH +0.90 (p < 0.001); DH × task interaction coef = −1.82 (p = 0.001, N = 155); Complex wheel vs. DH: d = 0.52, p = 0.25",
     "Crossover interaction confirmed; DH simple advantage confirmed; wheel complex advantage directional"],
    ["H3", "Saturation",
     "Central node processing load increases with task complexity in centralized topologies",
     "Wheel Δsat = +0.023; DH Δsat = +0.013",
     "Directional; small magnitude"],
    ["H4", "Positional Status",
     "Positional status improves complex task quality in wheel and directed hierarchy",
     "DH: d = 0.60, p = 0.041 (N = 25 per cell); Wheel: d = 0.17, p = 0.705",
     "DH confirmed; wheel ns"],
    ["H5", "Positional Status",
     "In wheel topology, position of high-capability node does not moderate complex quality gain",
     "d = 0.04, p = 0.923",
     "Confirmed (null)"],
    ["H6", "Implicit/Declared Status",
     "Declared status produces higher simple task accuracy than implicit status in lattice",
     "h = 0.27, p = 0.435 (N = 30); original N = 10 estimate (h = 0.73) was sampling noise",
     "Not supported"],
    ["H7", "Implicit/Declared Status",
     "Declared and implicit status do not differ in complex task quality",
     "Declared numerically lowest; d = −0.50 vs. baseline, p = 0.279",
     "Consistent with null; declared trend warrants attention"],
]
new_t2 = make_table(merged_rows, col_widths_pct=[4, 14, 30, 36, 16], header_row=True)
body.remove(children[old_t4_idx])
body.insert(old_t4_idx, new_t2)
print("REPLACED old Table 4 with new merged Table 2 (Hypotheses and Outcomes)")

# Refresh children list since we just modified it
children = list(body)
para_idx_map = {}
para_counter = 0
for ci, child in enumerate(children):
    if child.tag == f"{W}p":
        para_idx_map[para_counter] = ci
        para_counter += 1

# --- Delete old Table 1 (Hypothesis Summary) at after P#67, plus P#67 caption ---
old_t1_idx = find_table_after_para(67)
print(f"Old Table 1 at child index {old_t1_idx}")

# Capture the old T3 caption + sub-caption + table + note BEFORE deletion (for supp)
# Find P#127, P#128, table after, and P#129
p127_ci = para_idx_map[127]
p128_ci = para_idx_map[128]
old_t3_idx = find_table_after_para(128)
p129_ci = para_idx_map[129]
print(f"Old Table 3 region: P#127 ci={p127_ci}, P#128 ci={p128_ci}, table ci={old_t3_idx}, P#129 ci={p129_ci}")

# Save copies for supp
saved_t3_caption = copy.deepcopy(children[p127_ci])
saved_t3_subcap = copy.deepcopy(children[p128_ci])
saved_t3_table = copy.deepcopy(children[old_t3_idx])
saved_t3_note = copy.deepcopy(children[p129_ci])

# --- Build Figure 1 paragraph(s) for insertion at the Table 3 slot ---
# Caption + figure embedded
fig_caption_text = (
    "Figure 1. Performance landscape across topology and machine status condition. "
    "Top row: outcome metrics (a) simple-task accuracy and (b) complex-task quality score. "
    "Bottom row: communication tokens for (c) simple and (d) complex tasks (log color scale; cell labels show raw counts; "
    "unified scale across (c) and (d) for direct comparison). "
    "Topologies are ordered by simple-task baseline accuracy (descending). "
    "Cell entries show condition means; N = 10 per cell unless indicated. "
    "Cells marked \"n/a\" indicate topology-condition combinations not realized in the partially crossed design. "
    "Brackets highlight H1 (efficiency, simple), H4 (positional status, directed hierarchy complex), "
    "and H6 (declared vs. implicit, lattice simple). H3 (saturation) reported in Table 2."
)
fig_caption_para = make_paragraph(fig_caption_text, font_size_half_pts=20,
                                  alignment="left")

# Add image relationship and embed PNG
# Read existing relationships
rels_xml = name_to_data["word/_rels/document.xml.rels"].decode("utf-8")
rels_root = ET.fromstring(rels_xml)
# Find max rId
max_rid = 0
for rel in rels_root:
    rid = rel.get("Id", "")
    if rid.startswith("rId"):
        try:
            max_rid = max(max_rid, int(rid[3:]))
        except ValueError:
            pass
new_rid = f"rId{max_rid + 1}"

# Append new relationship for the image
new_rel = ET.SubElement(rels_root,
                         "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
new_rel.set("Id", new_rid)
new_rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
new_rel.set("Target", "media/figure1_heatmap.png")

# Read PNG bytes
png_bytes = FIG.read_bytes()
print(f"Loaded figure: {len(png_bytes):,} bytes")

# Compute display size: keep aspect ratio. The PNG is wide.
# Use 6.5 inch width = 5,943,600 EMU (standard page text width with 1in margins)
from struct import unpack
# Get PNG dimensions
def png_dims(b):
    # PNG IHDR is at byte 16; width 4 bytes, height 4 bytes
    w = unpack(">I", b[16:20])[0]
    h = unpack(">I", b[20:24])[0]
    return w, h
img_w_px, img_h_px = png_dims(png_bytes)
print(f"PNG dimensions: {img_w_px} × {img_h_px} px")

target_width_emu = int(6.5 * 914400)
aspect = img_h_px / img_w_px
target_height_emu = int(target_width_emu * aspect)
print(f"Display: {target_width_emu/914400:.2f}\" × {target_height_emu/914400:.2f}\"")

fig_para = make_figure_paragraph(new_rid, target_width_emu, target_height_emu)

# Add Content_Types entry for png if not present
ct_xml = name_to_data["[Content_Types].xml"].decode("utf-8")
if "image/png" not in ct_xml:
    # Add Default for png
    ct_xml = ct_xml.replace("<Default Extension=", "<Default Extension=\"png\" ContentType=\"image/png\"/><Default Extension=", 1)
    print("Added image/png to Content_Types")

# --- Now apply all positional deletions and insertions ---
# Order matters since indexes shift. Best approach: collect all delete-indices, then
# perform deletes in descending order, THEN do inserts (recompute indexes after deletes).

# Re-find indexes (we already have them above). Indexes:
# To delete:
#   children[old_t1_idx]      = old Table 1 (after P#67)
#   children[para_idx_map[67]] = P#67 caption
#   children[para_idx_map[127]] = P#127 caption (Table 3.)
#   children[para_idx_map[128]] = P#128 sub-caption
#   children[old_t3_idx]      = old Table 3
#   children[para_idx_map[129]] = P#129 note
#
# To insert at Table 3 slot:
#   fig_caption_para, fig_para — at the position where old_t3_idx lived

# Build list of indices to delete, sorted descending
indexes_to_delete = sorted({
    old_t1_idx,
    para_idx_map[67],
    para_idx_map[127],
    para_idx_map[128],
    old_t3_idx,
    para_idx_map[129],
}, reverse=True)
print(f"Deleting indexes (desc): {indexes_to_delete}")

# Compute the insertion index for figure: where old_t3_idx will be after deletions of
# indices < old_t3_idx. After deletion, the figure should sit where the Table 3 caption
# (P#127) used to be. P#127's index was para_idx_map[127], which is the smallest index in
# the Table 3 region.
fig_insert_target = para_idx_map[127]  # where Table 3 caption was
# Count how many deletion indices fall strictly before fig_insert_target
n_before = sum(1 for i in indexes_to_delete if i < fig_insert_target)
fig_insert_after_delete = fig_insert_target - n_before
print(f"Figure will be inserted at child index {fig_insert_after_delete} after deletions")

# Apply deletions
for i in indexes_to_delete:
    body.remove(list(body)[i])

# Insert figure caption + figure
body.insert(fig_insert_after_delete, fig_caption_para)
body.insert(fig_insert_after_delete + 1, fig_para)
print("INSERTED Figure 1 caption + image")

# --- Append Supplementary Materials section ---
# Find the last child (was P#220 = empty paragraph, sectPr, etc.)
# We append before the sectPr if present
all_kids = list(body)
sectPr = None
for k in all_kids:
    if k.tag == f"{W}sectPr":
        sectPr = k
        break

supp_heading = make_paragraph("Supplementary Materials",
                               bold=True, font_size_half_pts=28, alignment="left")
supp_table_caption_text = "Table S1. Simulation Results: All Conditions"
supp_table_caption = make_paragraph(supp_table_caption_text, bold=True,
                                     font_size_half_pts=22)

# Reuse the saved old Table 3 sub-caption + table + note
# Modify the saved sub-caption text to remove the leading "Table 3." reference if any
# (the sub-caption is "Simple task: proportion correct (N = 10 per cell)..." — no T3 ref)

if sectPr is not None:
    sect_idx = list(body).index(sectPr)
    body.insert(sect_idx, supp_heading)
    body.insert(sect_idx + 1, supp_table_caption)
    body.insert(sect_idx + 2, saved_t3_subcap)
    body.insert(sect_idx + 3, saved_t3_table)
    body.insert(sect_idx + 4, saved_t3_note)
else:
    body.append(supp_heading)
    body.append(supp_table_caption)
    body.append(saved_t3_subcap)
    body.append(saved_t3_table)
    body.append(saved_t3_note)
print("APPENDED Supplementary Materials section with Table S1")

# --- Serialize and write back to zip ---
new_doc_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
new_rels_xml = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True).decode("utf-8")

# Write everything back to a new zip
name_to_data["word/document.xml"] = new_doc_xml.encode("utf-8")
name_to_data["word/_rels/document.xml.rels"] = new_rels_xml.encode("utf-8")
name_to_data["word/media/figure1_heatmap.png"] = png_bytes
name_to_data["[Content_Types].xml"] = ct_xml.encode("utf-8")

with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zout:
    for n, data in name_to_data.items():
        zout.writestr(n, data)

print(f"\n✓ V13 written to {DST}")
print(f"  Size: {DST.stat().st_size:,} bytes")
