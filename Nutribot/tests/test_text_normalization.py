from services.text_normalization import normalize_name


def test_lowercases_and_strips_accents():
    assert normalize_name("Fréjol, Negro") == "frejol, negro"


def test_collapses_whitespace_and_trims():
    assert normalize_name("  Arroz   blanco  ") == "arroz blanco"


def test_handles_n_tilde():
    assert normalize_name("Ñame") == "name"
