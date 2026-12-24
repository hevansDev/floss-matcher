"""Reading the thread key out of a pattern PDF."""
import pytest

from floss_matcher.pdf_import import PdfImportError, find_threads, page_texts


def test_brand_prefixes_and_lists_are_read():
    assert find_threads(["Use DMC 310, 321, 666 and Anchor 403."]) == ["dmc 310", "dmc 321", "dmc 666", "anchor 403"]


def test_a_key_table_is_read_in_order_without_repeats():
    page = "DMC Floss Key\nSymbol  Number  Name          Stitches\n■  310  Black  1204\n▲  321  Red  88\n●  B5200  Snow White  12\n■  310  Black  4"
    assert find_threads([page]) == ["dmc 310", "dmc 321", "dmc B5200"]


def test_colour_names_identify_threads_without_a_heading():
    assert find_threads(["x 415 Pearl Gray    o 318 Steel Gray LT"]) == ["dmc 415", "dmc 318"]


def test_grid_rulers_page_numbers_and_prose_are_not_threads():
    chart = "DMC colour chart\n 10   20   30   40   50\n10\n\n20\nPage 3 of 12\n  2 / 2\nDesign size 150 x 200 stitches"
    assert find_threads([chart]) == []


def test_instructions_on_the_key_page_are_not_threads():
    page = "DMC thread key\n2 strands for cross stitch\n14 count Aida\n1. Start in the centre\n3 skeins of each colour\n310  Black"
    assert find_threads([page]) == ["dmc 310"]


def test_row_numbers_beside_a_key_table_are_not_threads():
    page = "Floss list, DMC\nN  Symbol  Number  Name\n1     \u25a0     DMC 310    Black    1867\n2    x   DMC 437    Tan - Light    123"
    assert find_threads([page]) == ["dmc 310", "dmc 437"]


def test_a_document_that_only_names_anchor_is_read_as_anchor():
    assert find_threads(["Anchor thread key\n  403  Black\n  46  Red"]) == ["anchor 403", "anchor 46"]


def make_pdf(path, lines):
    """A one-page PDF with real text, small enough to write by hand."""
    body = "BT /F1 12 Tf 14 TL 50 780 Td " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for n, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{obj}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


def test_a_real_pdf_file_is_read(tmp_path):
    pytest.importorskip("pypdf")
    pdf = make_pdf(tmp_path / "Winter robin.pdf", ["DMC thread key", "310 Black 1204", "321 Red 88"])
    assert find_threads(page_texts(pdf)) == ["dmc 310", "dmc 321"]


def test_a_file_that_is_not_a_pdf_is_explained(tmp_path):
    pytest.importorskip("pypdf")
    path = tmp_path / "x.pdf"
    path.write_bytes(b"not a pdf")
    with pytest.raises(PdfImportError, match="couldn't be read"):
        page_texts(path)
