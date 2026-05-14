# github/ — Export folder

Copied materials prepared for GitHub upload. **Not the canonical source.**

## What this is

A staging area for a clean GitHub presentation of the M2M Bavelas Groups simulation and analysis. Files here are copies. Originals remain in the parent project folder.

## Refresh model

- Treat this folder as **derived**. Do not edit files here as the primary copy.
- When the parent project changes, refresh by re-copying from the canonical source, not by editing the export in place.
- Future re-exports may overwrite anything added directly here.
- A future CoMSES deposit may pull from the same staging.

## What was copied

The contents of `Science Advances Submission/` were lifted into the root of `github/` because that subfolder is already organized as a clean submission bundle:

- `code/simulation/` — agent-based simulation (`agent.py`, `simulation.py`, `batch_runner.py`, `config.py`, `run.py`, `scorer.py`, `task_generator.py`, `topologies.py`, `bavelas_sim.html`).
- `code/analysis/` — analysis scripts (`build_v13.py`, `figure1_heatmap_mockups.py`, `regression_analysis.py`, `stats_check.py`).
- `data/` — final results CSVs (post-correction; see `DATA_CORRECTIONS.md`).
- `figures/` — final figure assets (`figure1_heatmap.pdf`, greyscale variant, `figure1_option_C_4panel.png`).
- `main/` — Science Advances draft manuscript (Markdown) and V13 baseline reference.
- `supplementary/` — supplementary materials staging.
- `MANIFEST.md` — bundle manifest.

Plus from the project root:

- `README.md`, `PROJECT_LOG.md` — overview and history.
- `references/` — author preprint PDFs used as references.

## What was deliberately excluded

- `Paper_ M2M Bavelas Groups -20260413T222014Z-3-001/` — Google Drive download artifact duplicating the project; not authoritative.
- Top-level `analysis/`, `simulation/`, `data/`, `manuscript/` — superseded by the cleaner `Science Advances Submission/` bundle (largely the same code/data minus archived drafts and `__pycache__`).
- `simulation/__pycache__/`, all `.pyc` files.
- `manuscript/*.docx`, `*.gdoc` — manuscript artifacts belong with the paper, not the code repo.
- `data/_archive_pre_fix/` — pre-correction CSVs; the corrected versions are in the bundle.
- `_claude_memory.md` — private session notes.
- `analysis/figure1_*` early mockups (PDFs/PNGs) — only the finals from `Science Advances Submission/figures/` are kept.

## Uncertain inclusion decisions

- **`references/Brashears_Ferrer_Gladstone_April_*.pdf`** — author preprints. Confirm they may be redistributed under the relevant journal's preprint policy before making public.
- **`main/M2M Bavelas Groups V14 Science Advances Draft.md`** — current manuscript Markdown. Standard practice varies on whether to keep the manuscript in the code repo. Move to a `manuscript/` folder or drop before upload depending on preference.
- **`main/V13_baseline_for_reference.docx`** — a Word reference baseline; consider whether this belongs in a public repo.

## Outstanding items before upload

- Add a `LICENSE` (MIT or Apache-2.0 for code).
- Add a `CITATION.cff` once authorship/citation form is finalized.
- Decide whether to keep manuscript Markdown in this repo or split into a separate manuscript repo.
- Verify the preprint PDFs in `references/` may be redistributed.
- Confirm `data/DATA_CORRECTIONS.md` explains the correction clearly for an outside reader.
