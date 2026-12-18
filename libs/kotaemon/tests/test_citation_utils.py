from kotaemon.indices.qa.utils import find_start_end_phrase

CONTEXT = "Fixed-size chunking is a baseline method for retrieval."


def test_find_start_end_phrase_with_both_phrases():
    match, matched_length = find_start_end_phrase(
        "fixed-size chunking is", "baseline method", CONTEXT
    )
    assert match == (0, 40)
    assert matched_length == 37


def test_find_start_end_phrase_with_start_phrase_only():
    # The model sometimes omits the end phrase, leaving it as None.
    # Matching should use the start phrase instead of raising.
    match, matched_length = find_start_end_phrase(
        "fixed-size chunking is", None, CONTEXT
    )
    assert match == (0, 22)
    assert matched_length == 22


def test_find_start_end_phrase_with_end_phrase_only():
    match, matched_length = find_start_end_phrase(None, "baseline method", CONTEXT)
    assert match == (25, 40)
    assert matched_length == 15


def test_find_start_end_phrase_with_no_phrases():
    match, matched_length = find_start_end_phrase(None, None, CONTEXT)
    assert match is None
    assert matched_length == 0
