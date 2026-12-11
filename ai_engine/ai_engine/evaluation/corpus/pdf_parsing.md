# PDF parsing notes

A PDF stores positioned glyphs rather than paragraphs, so text extraction has to rebuild the reading order. Two-column scientific papers are a classic failure case: a naive extractor reads straight across both columns and interleaves unrelated sentences.

PyMuPDF extracts text page by page quickly and reports the bounding box of every block, which makes it possible to highlight the exact location of a cited passage. Layout-aware tools such as Docling go further and recover headings, tables and figure captions as structured elements.

Tables should be kept as structured rows and cells rather than flattened into a line of numbers, otherwise a model cannot tell which value belongs to which column. Equations and figures are usually stored with their captions and page location so they can be referenced even when their content is not searchable.

Scanned documents contain images of text and need optical character recognition before any of this works. OCR output should carry a confidence score so that low-quality pages can be flagged to the user instead of being trusted like born-digital text.
