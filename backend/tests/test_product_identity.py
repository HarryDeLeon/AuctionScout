from app.research.identity import ItemCondition, ProductIdentityExtractor


def test_extracts_core_identity_fields_from_spec_like_title():
    extractor = ProductIdentityExtractor()
    identity = extractor.extract(
        title="NEW MILWAUKEE SDS-MAX CORE CONCRETE BIT 4x11-3/8",
        description="Likely model 48-20-5432. UPC 045242315604",
    )

    assert identity.brand == "Milwaukee"
    assert identity.shank_type == "SDS-Max"
    assert identity.diameter_inches == 4.0
    assert identity.overall_length_inches == 11.375
    assert identity.manufacturer_part_number == "48-20-5432"
    assert identity.upc == "045242315604"
    assert identity.identifiers_verified is True
    assert identity.condition == ItemCondition.NEW


def test_detects_multiple_part_numbers_as_alternatives():
    extractor = ProductIdentityExtractor()
    identity = extractor.extract(
        title="Milwaukee part 48-20-5432 compare to 48-20-5433",
        description="SDS max core bit",
    )

    assert identity.manufacturer_part_number == "48-20-5432"
    assert identity.alternative_part_numbers == ["48-20-5433"]
    assert any("Multiple possible part numbers" in note for note in identity.extraction_notes)


def test_upc_must_pass_check_digit_validation():
    extractor = ProductIdentityExtractor()
    identity = extractor.extract(
        title="Milwaukee core bit UPC 123456789013",
        description="new",
    )

    assert identity.upc is None
    assert identity.identifiers_verified is False


def test_condition_detection_for_parts_overrides_generic_used():
    extractor = ProductIdentityExtractor()
    identity = extractor.extract(
        title="Used rotary hammer bit for parts not working",
        description=None,
    )

    assert identity.condition == ItemCondition.FOR_PARTS
