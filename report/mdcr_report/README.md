# MDCR Course Report

This directory contains a modular ACM-style report for the Model-Driven Code Review Agent course project.

## Structure

- `main.tex`: top-level ACM paper file.
- `sections/*.tex`: individual report sections.
- `figures/*.tex`: LaTeX figure fragments.
- `references.bib`: project bibliography.
- `acmart.cls` and `ACM-Reference-Format.bst`: copied from the downloaded ACM template for local compilation.

## Build

If a LaTeX distribution is installed:

```bash
pdflatex main
bibtex main
pdflatex main
pdflatex main
```

The report is intentionally split into sections so that the long course report can be expanded without making `main.tex` hard to maintain.

## Course Requirement Mapping

The report explicitly covers:

1. Topic selection.
2. Intelligent model-driven solution.
3. Technical implementation details.
4. Experimental comparison between model-driven mode and pure-LLM mode.

The current experimental section includes a pilot result and a table template for the final batch comparison.

