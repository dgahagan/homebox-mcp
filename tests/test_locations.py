"""_find_location: resolve a location by bare name or /-separated path suffix."""
from __future__ import annotations

import httpx


def _tree(router, tree):
    router.get("/entities/tree").mock(return_value=httpx.Response(200, json=tree))


def test_find_location_unique_bare_name(router, good_status):
    _tree(router, [{
        "id": "g1", "name": "Garage",
        "children": [{"id": "s1", "name": "Shelf", "children": []}],
    }])
    import homebox_mcp as hb
    match, err = hb._find_location("Shelf")
    assert err is None
    assert match["id"] == "s1"
    assert match["path"] == "Garage/Shelf"


def test_find_location_ambiguous_bare_name(router, good_status):
    _tree(router, [
        {"id": "a", "name": "Parent A",
         "children": [{"id": "sa", "name": "Shelf", "children": []}]},
        {"id": "b", "name": "Parent B",
         "children": [{"id": "sb", "name": "Shelf", "children": []}]},
    ])
    import homebox_mcp as hb
    match, err = hb._find_location("Shelf")
    assert match is None
    assert "ambiguous" in err
    assert "Parent A/Shelf" in err
    assert "Parent B/Shelf" in err


def test_find_location_path_suffix_disambiguates(router, good_status):
    _tree(router, [
        {"id": "a", "name": "Parent A",
         "children": [{"id": "sa", "name": "Shelf", "children": []}]},
        {"id": "b", "name": "Parent B",
         "children": [{"id": "sb", "name": "Shelf", "children": []}]},
    ])
    import homebox_mcp as hb
    match, err = hb._find_location("Parent B/Shelf")
    assert err is None
    assert match["id"] == "sb"


def test_find_location_unknown(router, good_status):
    _tree(router, [{"id": "g1", "name": "Garage", "children": []}])
    import homebox_mcp as hb
    match, err = hb._find_location("Basement")
    assert match is None
    assert "no location named" in err


# Names may themselves contain "/" (e.g. "A / B"). Refs are split on "/", so
# matching compares tree names split the same way, anchored at a name boundary.
SLASH_TREE = [
    {"id": "g", "name": "Garage",
     "children": [{"id": "qr", "name": "Q / R",
                   "children": [{"id": "qrs", "name": "Top Shelf", "children": []}]}]},
    {"id": "ab", "name": "A / B",
     "children": [{"id": "abs", "name": "Shelf", "children": []}]},
]


def test_find_location_name_containing_slash(router, good_status):
    _tree(router, SLASH_TREE)
    import homebox_mcp as hb
    for ref in ("A / B", "a/b"):
        match, err = hb._find_location(ref)
        assert err is None, ref
        assert match["id"] == "ab"
        assert match["path"] == "A / B"


def test_find_location_nested_name_containing_slash(router, good_status):
    _tree(router, SLASH_TREE)
    import homebox_mcp as hb
    for ref in ("Garage/Q / R", "Q / R"):
        match, err = hb._find_location(ref)
        assert err is None, ref
        assert match["id"] == "qr"
        assert match["path"] == "Garage/Q / R"


def test_find_location_path_through_slash_name(router, good_status):
    _tree(router, SLASH_TREE)
    import homebox_mcp as hb
    match, err = hb._find_location("Garage/Q / R/Top Shelf")
    assert err is None
    assert match["id"] == "qrs"
    match, err = hb._find_location("A / B/Shelf")
    assert err is None
    assert match["id"] == "abs"


def test_find_location_slash_name_fragment_does_not_match(router, good_status):
    _tree(router, SLASH_TREE)
    import homebox_mcp as hb
    for ref in ("R", "B", "R/Top Shelf"):
        match, err = hb._find_location(ref)
        assert match is None, ref
        assert "no location named" in err


def test_find_location_slash_name_vs_nested_path_is_ambiguous(router, good_status):
    # "A / B" at the top level and "B" inside "A" both match "A/B".
    _tree(router, [
        {"id": "ab", "name": "A / B", "children": []},
        {"id": "a", "name": "A",
         "children": [{"id": "b", "name": "B", "children": []}]},
    ])
    import homebox_mcp as hb
    for ref in ("A/B", "A / B"):
        match, err = hb._find_location(ref)
        assert match is None, ref
        assert "ambiguous — 2 locations match" in err
        assert "A / B" in err
        assert "A/B" in err
