from statiegeld.models import ProductType
from statiegeld.openfoodfacts import classify


def test_classify_prefers_packaging_tags() -> None:
    assert classify(["en:PET-Bottle"], "can", "") == ProductType.BOTTLE


def test_classify_matches_whole_words_only() -> None:
    assert classify([], "pecan petit", "") == ProductType.UNKNOWN
    assert classify([], "Blik", "33 cl") == ProductType.CAN
