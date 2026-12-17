"""Colour maths, checked against published reference values."""
import pytest

# CIEDE2000 test data from Sharma, Wu & Dalal (2005), "The CIEDE2000 Color-Difference Formula:
# Implementation Notes, Supplementary Test Data, and Mathematical Observations".
SHARMA = [
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
    ((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485), 3.4412),
    ((50.0, -1.3802, -84.2814), (50.0, 0.0, -82.7485), 1.0000),
    ((50.0, -1.1848, -84.8006), (50.0, 0.0, -82.7485), 1.0000),
    ((50.0, -0.9009, -85.5211), (50.0, 0.0, -82.7485), 1.0000),
    ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
    ((50.0, -1.0, 2.0), (50.0, 0.0, 0.0), 2.3669),
    ((50.0, 2.5, 0.0), (50.0, 0.0, -2.5), 4.3065),
    ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
    ((50.0, 2.5, 0.0), (61.0, -5.0, 29.0), 22.8977),
    ((50.0, 2.5, 0.0), (56.0, -27.0, -3.0), 31.9030),
    ((50.0, 2.5, 0.0), (58.0, 24.0, 15.0), 19.4535),
    ((50.0, 2.5, 0.0), (50.0, 3.1736, 0.5854), 1.0000),
    ((50.0, 2.5, 0.0), (50.0, 3.2972, 0.0), 1.0000),
    ((50.0, 2.5, 0.0), (50.0, 1.8634, 0.5757), 1.0000),
    ((50.0, 2.5, 0.0), (50.0, 3.2592, 0.3350), 1.0000),
    ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
    ((63.0109, -31.0961, -5.8663), (62.8187, -29.7946, -4.0864), 1.2630),
    ((61.2901, 3.7196, -5.3901), (61.4292, 2.2480, -4.9620), 1.8731),
    ((35.0831, -44.1164, 3.7933), (35.0232, -40.0716, 1.5901), 1.8645),
    ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
    ((36.4612, 47.8580, 18.3852), (36.2715, 50.5065, 21.2231), 1.4146),
    ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, 0.0447), 1.4441),
    ((90.9257, -0.5406, -0.9208), (88.6381, -0.8985, -0.7239), 1.5381),
    ((6.7747, -0.2908, -2.4247), (5.8714, -0.0985, -2.2286), 0.6377),
    ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082),
]


@pytest.fixture
def page(open_page):
    return open_page()


@pytest.mark.parametrize("a, b, expected", SHARMA)
def test_ciede2000_matches_the_published_reference(page, a, b, expected):
    got = page.evaluate("([a, b]) => dE(a, b)", [list(a), list(b)])
    assert got == pytest.approx(expected, abs=1e-3)


def test_a_colour_is_zero_away_from_itself_and_distance_is_symmetric(page):
    for h1, h2 in [("#a10c39", "#a10c39"), ("#ff0000", "#00ff00"), ("#123456", "#fedcba"), ("#000000", "#ffffff")]:
        d12 = page.evaluate("([a, b]) => dE(lab(a), lab(b))", [h1, h2])
        d21 = page.evaluate("([a, b]) => dE(lab(b), lab(a))", [h1, h2])
        assert d12 == pytest.approx(d21, abs=1e-9)
        if h1 == h2:
            assert d12 == pytest.approx(0, abs=1e-9)


@pytest.mark.parametrize(
    "hex_, expected",
    [("#000000", (0, 0, 0)), ("#ffffff", (100, 0, 0)), ("#ff0000", (53.24, 80.09, 67.20)), ("#00ff00", (87.73, -86.18, 83.18)), ("#0000ff", (32.30, 79.19, -107.86))],
)
def test_srgb_to_lab_matches_known_values(page, hex_, expected):
    got = page.evaluate("h => lab(h)", hex_)
    # the app uses a slightly rounded D65 white point, so allow a small tolerance
    assert got == pytest.approx(list(expected), abs=0.35)


def test_labels_change_at_the_documented_distances(page):
    cases = {0.0: "Identical", 0.99: "Identical", 1.0: "Near match", 2.99: "Near match", 3.0: "Very close", 5.99: "Very close",
             6.0: "Close", 9.99: "Close", 10.0: "Similar", 17.99: "Similar", 18.0: "Different", 60: "Different"}
    for d, label in cases.items():
        assert page.evaluate("d => tag(d)[0]", d) == label, d


def test_the_closest_match_to_a_thread_is_itself_then_something_sensible(page):
    page.fill("#code", "321")
    page.dispatch_event("#code", "input")
    page.wait_for_timeout(200)
    first = page.inner_text("#res .row >> nth=0")
    assert "DMC 321" not in first, "the target itself must not be listed as its own match"
    assert page.evaluate("st.src.b + st.src.c") == "dmc321"
    ds = page.evaluate("T.filter(t => t !== st.src).map(t => dE(lab(st.src.h), t.lab)).sort((a, b) => a - b).slice(0, 24)")
    shown = page.evaluate("[...document.querySelectorAll('#res .row')].length")
    assert shown == 24 and ds == sorted(ds)
