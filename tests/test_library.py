"""Adding a chart PDF to the pattern library."""
import pytest

pytest.importorskip("pypdf")
pytest.importorskip("pypdfium2")

from floss_matcher import library  # noqa: E402


def chart_pdf(path, pages):
    """pages: a list of [(x, y, text)] placed on A4 pages in a fixed-width font."""
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"]
    for i, items in enumerate(pages):
        body = " ".join(f"BT /F1 10 Tf {x} {y} Td ({t}) Tj ET" for x, y, t in items)
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {5 + 2 * i} 0 R "
                       "/Resources << /Font << /F1 3 0 R >> >> >>")
        objects.append(f"<< /Length {len(body)} >>\nstream\n{body}\nendstream")
    out, offsets = "%PDF-1.4\n", []
    for n, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{obj}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


KEY = [(50, 780, "DMC thread key"), (50, 760, "x"), (80, 760, "310"), (130, 760, "Black"),
       (50, 740, "o"), (80, 740, "321"), (130, 740, "Red")]
# 8 wide, 5 high, 12pt squares, with an empty square at column 3 of the middle row
GRID = [(100 + 12 * c, 600 - 12 * r, "x" if r < 2 else "o") for r in range(5) for c in range(8) if (c, r) != (3, 2)]


def test_a_chart_gets_a_grid_matched_to_its_key(tmp_path):
    meta = library.add_pattern(chart_pdf(tmp_path / "Robin.pdf", [KEY, GRID]), tmp_path / "lib")
    assert meta["name"] == "Robin" and meta["threads"] == ["dmc 310", "dmc 321"]
    [page] = meta["pages"]  # the key page is not a chart page
    assert (page["grid"]["cols"], page["grid"]["rows"], len(page["cells"])) == (8, 5, 39)
    assert [3, 2] not in [c[:2] for c in page["cells"]]
    assert sum(1 for c in page["cells"] if c[2] == 0) == 16
    assert page["grid"]["dx"] == pytest.approx(12 * page["w"] / 595, rel=0.02)
    assert library.page_uri(tmp_path / "lib", meta["id"], 0).startswith("data:image/png;base64,iVBOR")


def test_a_chart_with_no_symbols_still_shows_its_pages(tmp_path):
    meta = library.add_pattern(chart_pdf(tmp_path / "Plain.pdf", [[(50, 700, "Hello")]]), tmp_path / "lib")
    assert meta["threads"] == [] and meta["pages"][0]["grid"] is None


def test_progress_is_kept_and_delete_removes_only_that_pattern(tmp_path):
    root = tmp_path / "lib"
    meta = library.add_pattern(chart_pdf(tmp_path / "Robin.pdf", [KEY, GRID]), root)
    library.save_progress(root, meta["id"], {"done": {"0": ["0,0", "99,99"]}})
    [listed] = library.list_patterns(root)
    assert (listed["done"], listed["total"]) == (1, 39)
    with pytest.raises(ValueError):
        library.delete_pattern(root, "..")
    library.delete_pattern(root, meta["id"])
    assert library.list_patterns(root) == [] and root.is_dir()


def test_symbols_on_unprintable_codes_are_matched_from_a_tightly_spaced_key():
    """Real symbol fonts use codes such as U+0087, and a space in the key is narrow."""
    from floss_matcher.chart import key_symbols

    def run(text, x, y=700, h=12.0):
        out = []
        for ch in text:
            if ch != " ":
                out.append((ch, x + 2.75, y, h, 5.5))
            x += 2.5 if ch == " " else 5.5
        return out

    line = run("\x87", 60) + run("DMC 701", 85)
    assert key_symbols([line], ["dmc 701"]) == {"\x87": 0}
