# Editable Microsoft Word manuscripts

| Manuscript | Editable Word file | LaTeX reference | LibreOffice print preview |
| --- | --- | --- | --- |
| Focused certificate-lineage article | [certificate_lineage.docx](../certificate_lineage.docx) | [6 pages](../certificate_lineage.pdf) | [6 pages](previews/certificate_lineage.pdf) |
| Complete article with appendices | [main.docx](../main.docx) | [23 pages](../main.pdf) | [26 pages](previews/main.pdf) |

Both editions use editable paragraphs, native Word tables and Office Math. The full edition contains 17 data tables, 370 math objects including 29 numbered displays, four illustrated figures and 33 references. The focused edition contains three data tables, 22 math objects, one figure and 16 references. Figures carry vector artwork and a raster fallback. To edit the drawing components, use the source SVG. Numbered citations and references reflect the corresponding TeX build.

The previews were rendered with LibreOffice Writer 26.8.3. The complete edition gives two long appendix equations the full text width. Equation (13) breaks before the inequality in Word. Both previews passed the horizontal text-boundary check after rendering. Float placement, line wrapping and page breaks differ from LaTeX. Microsoft Word desktop pagination remains unverified.

Regenerate the current editions from the repository root with Tectonic on the path.

```sh
uv run --no-project --with pypandoc-binary --with python-docx python manuscript/scripts/export_focused_docx.py
uv run --no-project --with pypandoc-binary --with python-docx python manuscript/scripts/export_full_docx.py
```

## Archived single-column Word edition

The November 11 single-column Word edition predates the current complete manuscript. The counts, font information and validation results below describe that archived edition.

Open [the archived document](archive/2026-11-11/main.docx) in **Microsoft Word desktop**. This replaces the earlier PDF-derived export. It is built from the LaTeX source, not from PDF text extraction or page screenshots.

The document contains editable prose, real Word data tables, native Office Math (OMML) equations, and the four original figure images. Equations can be selected and edited using Word's Equation tools. Figure images remain image objects, as they are in the LaTeX source; their internal diagram elements are not Word shapes.

The archived export follows the earlier single-column A4 layout, one-inch margins, LaTeX text fonts, title block, dark-blue headings, running header, page-number fields, booktabs-style tables and numbered theorem/equation references. The bibliography uses the actual IEEEtran-generated `.bbl` text, with 35 entries. Cross-reference numbers are resolved during export rather than stored as live Word cross-reference fields.

## What has and has not been verified

- 427 native Office Math objects; 34 numbered display equations.
- 15 editable data tables, plus 34 borderless tables used to position display equations and their numbers.
- Four original image objects; six complete embedded font faces.
- Microsoft Open XML SDK 3.3.0 validation targeting Office 2019: **zero schema errors**. See `office_validation.json`.
- Font embedding data, equation numbers, table/image counts and manuscript-source hashes are checked separately.
- The LaTeX sources and `main.pdf` are unchanged.

**Exact 1:1 visual identity has not been established.** Microsoft Word desktop is not available in this environment for final rendering. An available LibreOffice renderer ignores the OMML font sizes on reimport and substitutes equation fonts; its pagination is not a reliable prediction of Word desktop. Schema validity confirms document structure, not visual identity.

Word and LaTeX have different line-breaking and float-placement rules. A few long equations are wrapped or reduced in size in the Word export so their complete mathematical content remains visible. The original PDF itself has an over-wide piecewise cost equation. These changes affect the Word layout only. The Word document is an editable counterpart, not a claim of a pixel-identical LaTeX facsimile.

## Regenerating the historical edition from its original source

Compile requirements: Tectonic. Python dependencies can be isolated with uv:

```bash
uv run --with pypandoc-binary --with python-docx --with pymupdf python manuscript/scripts/export_docx.py
```

The exporter compiles LaTeX into a temporary directory to recover numbering and bibliography entries; it does not replace the manuscript PDF. `--aux /path/to/main.aux` reuses an existing matching LaTeX build for conversion development.

`export_manifest.json` records source hashes and structural checks. `ooxml_property_order.json` records property ordering checked with Microsoft's Open XML SDK, so the Python exporter can write valid properties without requiring .NET.

## Fonts and provenance

Complete font faces are embedded for further editing, rather than only the characters currently used. Original font files and license notices are included in `fonts/` in case a particular Word installation requires local font installation.

- TeX Gyre TermesX text faces: [CTAN newtx distribution](https://ctan.org/pkg/newtx).
- TeX Gyre Termes Math: [CTAN TeX Gyre Math distribution](https://ctan.org/pkg/tex-gyre-math).
- Latin Modern Mono: [CTAN Latin Modern distribution](https://ctan.org/pkg/lm).
- [Microsoft's Word font-part specification](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-oe376/1663dabc-5d98-463f-889e-bcd9b77c3d34) describes the embedded-font format.

Original names, font data and license notices are retained. GUST and LPPL license texts are included alongside the fonts.
