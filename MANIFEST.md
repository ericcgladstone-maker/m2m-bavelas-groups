# Science Advances Submission — Manifest

Project: Communication topology shapes collective problem solving in networks of machine agents
Target journal: Science Advances (Research Article)
Folder created: 2026-05-12
Status: pre-build. The main-text DOCX, supplementary DOCX, and final figures have not yet been generated. This folder contains the V14 working draft and all source assets required to build them.

---

## Folder map

```
Science Advances Submission/
├── MANIFEST.md                              (this file)
├── main/                                    Main-text manuscript
│   ├── M2M Bavelas Groups V14 Science Advances Draft.md
│   └── V13_baseline_for_reference.docx      Predecessor; not for submission
├── figures/                                 Figure source assets
│   ├── figure1_option_C_4panel.png          V13 4-panel heatmap (source for V14 Fig 3 Component A)
│   ├── figure1_heatmap.{png,pdf}            2-panel landscape (alternate Fig 3 source)
│   └── figure1_heatmap_greyscale.{png,pdf}  Greyscale-readable variant
├── supplementary/                           (empty; built from V14 draft + S1-S10 list)
├── data/                                    Post-fix CSVs (310 trials, 5 files)
│   ├── DATA_CORRECTIONS.md
│   └── M2M_Bavelas_Groups_results_*.csv (5 files)
└── code/
    ├── analysis/
    │   ├── stats_check.py                   H1-H8 inferential stats
    │   ├── regression_analysis.py           LPM, OLS, interaction models
    │   ├── figure1_heatmap_mockups.py       Figure generation
    │   └── build_v13.py                     V12 to V13 docx build (reference)
    └── simulation/
        ├── bavelas_sim.html                 Browser simulator
        └── *.py                             Python simulation modules
```

---

## What is in this folder

### main/
- `M2M Bavelas Groups V14 Science Advances Draft.md` — working draft with all nine V14 deliverables (revised title and abstract, Introduction, Results, Discussion, figure plan, supplementary list, resolved author queries, optional future robustness checks, SA fit memo). All statistics preserved verbatim from V13. Abstract within the 150-word SA ceiling.
- `V13_baseline_for_reference.docx` — the V13 manuscript that V14 is built from. Not part of the submission. Retained so the build pipeline can diff against it.

### figures/
Source assets for Figure 3 (Main performance results). The V14 figure plan calls for five main-text figures total. Of those, only Figure 3 has existing source assets. Figures 1, 2, 4, and 5 require new generation. See "Build queue" below.

### supplementary/
Empty at present. The supplementary DOCX will be assembled from V14 Section 6 (S1 through S10) during the build.

### data/
The five canonical post-fix CSVs (310 trials, 22 conditions). `DATA_CORRECTIONS.md` documents the pre-fix to post-fix transition. Three pre-fix CSVs that analysis scripts ignore are not included.

### code/analysis/
The four scripts that reproduce the inferential pipeline and the figure draft. `verify_stats.py` is intentionally excluded (broken Windows-path hardcode, partial CSV set).

### code/simulation/
The browser-based simulator (`bavelas_sim.html`, self-contained, requires user-supplied Anthropic API key) and the Python simulation modules.

---

## Build queue (not yet executed)

The following steps remain before this folder is submission-ready.

1. **Convert V14 draft .md to main-text DOCX.** Apply Times New Roman font, double-spaced lines, line numbers, no headers/footers, single-column. Insert numbered references (currently author-date). Embed Figures 1 through 5 with captions. Output: `main/M2M_Bavelas_Groups_SA_main.docx`.

2. **Generate Figure 1 (Conceptual model and topologies).** New schematic, three panels: Bavelas logic to M2M (A), six topologies at uniform scale (B), task demands to structural mechanisms (C). Vector format. New script required.

3. **Generate Figure 2 (Experimental design).** New schematic, three panels: partially crossed design matrix (A), model assignment diagram (B), trial flow and information isolation (C). Vector format. New script required.

4. **Build Figure 3 (Main performance results).** Component A: two-panel landscape heatmap of simple accuracy and complex quality. Component B: two inferential-contrast panels for d = 2.81 token contrast and DH × task interaction. Adapt `figure1_heatmap_mockups.py make_option_C` and write a new contrast-panel script.

5. **Build Figure 4 (Communication efficiency).** Two panels showing rounds and tokens by topology, simple and complex side by side. Log scale on tokens, explicit caption interpretation. New script reading the post-fix CSVs.

6. **Build Figure 5 (Capability placement and declared status).** Four-panel figure: DH positional effect (A), wheel hub-versus-peripheral (B), lattice declared-versus-implicit with N = 10 to N = 30 trajectory (C), optional deference index (D). New script.

7. **Assemble Supplementary Materials DOCX.** Sections S1 through S10 per V14 deliverable 6. Output: `supplementary/M2M_Bavelas_Groups_SA_supplementary.docx`.

8. **Convert references to numbered Science Advances style.** Prune decorative citations per RESOLVED 6 in the V14 draft.

9. **Apply Analysis Plan N update** per RESOLVED 1 in the V14 draft.

A build script `analysis/build_v14.py` will execute steps 1, 4, and 7. Steps 2, 3, 5, and 6 require new figure scripts. Step 8 is a citation-management pass.

---

## Outstanding decisions (resolved in V14 draft)

| ID | Topic | Resolution |
|----|-------|------------|
| RESOLVED 1 | Analysis Plan N inconsistency | Update to N = 80 (simple LPM) and N = 75 (complex OLS), with stated language |
| RESOLVED 2 | Judge dependence | Limitation only, no additional validation in this pass |
| RESOLVED 3 | Process-trace coding for all-channel | Hold for follow-up; remove "immediate priority" framing |
| RESOLVED 4 | Wheel directional complex advantage | Keep "highest directional quality" in abstract |
| RESOLVED 5 | Title | Bavelas out of title, retained in abstract and Intro Paragraph 3 |
| RESOLVED 6 | Reference pruning | Cut decorative domain cites at build time; full list in V14 |
| RESOLVED 7 | Stochastic variation | Limitation only, no duplicate-run check available |
| RESOLVED 8 | Behavioral deference re-derivation | Future work (OFR5), not in scope |

---

## Cross-references

- Working draft: `main/M2M Bavelas Groups V14 Science Advances Draft.md`
- Project log: `../PROJECT_LOG.md` (in project root)
- Memory pointer: `~/.claude/projects/.../memory/MEMORY.md`
- V13 build provenance: `code/analysis/build_v13.py`
