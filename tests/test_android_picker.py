import os

from floss_matcher.android_picker import copy_in


def test_a_chosen_file_is_copied_under_its_own_name_only(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"%PDF-1.4 chart")
    target = copy_in(os.open(source, os.O_RDONLY), tmp_path / "import", "../../My chart.pdf")
    assert target == tmp_path / "import" / "My chart.pdf" and target.read_bytes() == source.read_bytes()


def test_only_the_latest_copy_is_kept(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"x")
    copy_in(os.open(source, os.O_RDONLY), tmp_path / "import", "one.pdf")
    copy_in(os.open(source, os.O_RDONLY), tmp_path / "import", "two.pdf")
    assert [p.name for p in (tmp_path / "import").iterdir()] == ["two.pdf"]
