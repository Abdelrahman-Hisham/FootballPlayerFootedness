# Study Design: version index

| Version | Date | Files | Status |
|---|---|---|---|
| v1.3 | 2026-12-17 | `Footedness_Study_Design_v1.3.md` (source), `Footedness_Study_Design_v1.3.pdf` (generated) | **Governing** |
| v1.2 | 2026-12-16 | `Footedness_Study_Design_v1.2.pdf` | Superseded; kept for traceability |
| v1.1 | — | `Footedness_Study_Design_v1.1.pdf` | Superseded; kept for traceability |

The Markdown file is the single source of v1.3. Appendix A of v1.3 lists the changes from
v1.2, and `docs/decision_log.md` records the individual decisions.

To regenerate the PDF from this folder (pandoc 3.3, MiKTeX pdflatex):

```
pandoc Footedness_Study_Design_v1.3.md -o Footedness_Study_Design_v1.3.pdf --from markdown --pdf-engine=pdflatex --pdf-engine-opt=--disable-installer --toc --toc-depth=2 -V geometry:margin=2.3cm -V fontsize=10pt -V colorlinks=true -V linkcolor=teal -V urlcolor=teal -V toccolor=black
```
