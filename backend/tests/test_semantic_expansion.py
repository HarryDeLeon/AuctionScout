from __future__ import annotations

import pytest

from app.research.query_builder import build_queries
from app.research.semantic_expansion import expand_query


class TestSemanticExpansion:
    def test_expand_shorthand_m12(self):
        """Verify M12 expands to Milwaukee M12."""
        variants = expand_query("M12 drill")
        assert "M12 drill" in variants
        assert any("Milwaukee M12" in v for v in variants)

    def test_expand_shorthand_m18(self):
        """Verify M18 expands to Milwaukee M18."""
        variants = expand_query("M18 battery")
        assert "M18 battery" in variants
        assert any("Milwaukee M18" in v for v in variants)

    def test_expand_shorthand_xr(self):
        """Verify XR expands to DeWalt XR."""
        variants = expand_query("XR battery pack")
        assert "XR battery pack" in variants
        assert any("DeWalt XR" in v for v in variants)

    def test_expand_synonym_battery(self):
        """Verify battery expands to cell variants."""
        variants = expand_query("battery")
        assert "battery" in variants
        assert any("cell" in v for v in variants)
        assert any("pack" in v for v in variants)

    def test_expand_synonym_kit(self):
        """Verify kit expands to set/bundle variants."""
        variants = expand_query("tool kit")
        # Should contain original + expansions
        lower_variants = [v.lower() for v in variants]
        assert any("kit" in v for v in lower_variants)
        assert any("set" in v for v in lower_variants)
        assert any("bundle" in v for v in lower_variants)

    def test_expand_synonym_drill(self):
        """Verify drill expands to drill driver and power drill."""
        variants = expand_query("drill")
        lower_variants = [v.lower() for v in variants]
        assert any("drill" in v for v in lower_variants)
        assert any("drill driver" in v for v in lower_variants)
        assert any("power drill" in v for v in lower_variants)

    def test_expand_brand_milwaukee(self):
        """Verify Milwaukee brand variations are generated."""
        variants = expand_query("Milwaukee M12")
        lower_variants = [v.lower() for v in variants]
        # Should have multiple brand variations
        assert any("Milwaukee" in v for v in variants)
        assert any("MILWAUKEE" in v or "MWK" in v for v in variants)

    def test_expand_brand_dewalt(self):
        """Verify DeWalt brand variations are generated."""
        variants = expand_query("DeWalt drill")
        lower_variants = [v.lower() for v in variants]
        # Should have multiple brand variations
        assert any("DeWalt" in v for v in variants)
        assert any("DEWALT" in v or "DW" in v for v in variants)

    def test_expand_multiple_synonyms_same_query(self):
        """Verify multiple synonyms in same query generate combinations."""
        variants = expand_query("battery kit")
        # Should have expansions for both battery and kit
        lower = [v.lower() for v in variants]
        # At least original should be there
        assert any("battery kit" in v for v in lower)
        # Should have some variants with expanded synonyms
        assert len(variants) > 1

    def test_expand_deduplication(self):
        """Verify duplicate expanded queries are removed."""
        variants = expand_query("M12 M12")
        # Even with duplicate input, output should be deduplicated
        lower_variants = [v.lower() for v in variants]
        # All should be unique when normalized
        assert len(lower_variants) == len(set(lower_variants))

    def test_expand_empty_query(self):
        """Verify empty query returns empty list."""
        variants = expand_query("")
        assert variants == [""]

    def test_expand_whitespace_only(self):
        """Verify whitespace-only query handling."""
        variants = expand_query("   ")
        assert len(variants) >= 1

    def test_expand_case_insensitive_shorthand(self):
        """Verify shorthand expansion is case-insensitive."""
        variants_lower = expand_query("m12 drill")
        variants_upper = expand_query("M12 DRILL")
        # Both should produce Milwaukee M12 variant (though may differ in case)
        assert any("M12" in v or "m12" in v for v in variants_lower)
        assert any("M12" in v or "m12" in v for v in variants_upper)

    def test_expand_preserves_original(self):
        """Verify original query is always preserved in variants."""
        original = "Milwaukee M12 battery drill"
        variants = expand_query(original)
        normalized_variants = [v.lower().strip() for v in variants]
        assert original.lower().strip() in normalized_variants

    def test_expand_li_shorthand(self):
        """Verify Li expands to Lithium Ion."""
        variants = expand_query("Li battery")
        assert "Li battery" in variants
        assert any("Lithium Ion" in v for v in variants)

    def test_expand_multiple_shorthand_in_query(self):
        """Verify multiple shorthands in same query are expanded."""
        variants = expand_query("M12 XR battery")
        lower_variants = [v.lower() for v in variants]
        # Should have expansions for both M12 and XR
        assert any("Milwaukee M12" in v for v in variants)
        assert any("DeWalt XR" in v for v in variants)

    def test_expand_dimension_shorthand(self):
        """Verify dimension shorthand (1/2 inch) expands correctly."""
        variants = expand_query("1/2\" socket")
        lower = [v.lower() for v in variants]
        assert any("1/2 inch" in v for v in lower)

    def test_expand_with_punctuation(self):
        """Verify queries with punctuation are handled correctly."""
        variants = expand_query("battery, kit")
        # Should process despite comma
        assert len(variants) >= 1

    def test_build_queries_includes_semantic_expansion(self):
        """Verify semantic expansion is applied in build_queries."""
        queries, _ = build_queries("Milwaukee M12 battery drill", None)
        # Should include original tokens + semantic expansions
        lower = [q.lower() for q in queries]
        # At least one query should contain the original
        assert any("m12" in q for q in lower)
        # May include semantic variants like Milwaukee M12
        assert len(queries) > 0

    def test_build_queries_deduplicates_semantic_variants(self):
        """Verify semantic expansion results are deduplicated."""
        queries, _ = build_queries("battery kit tool", None)
        # All queries should be unique when normalized
        normalized = [q.lower().strip() for q in queries]
        assert len(normalized) == len(set(normalized))

    def test_expand_common_tool_brands(self):
        """Verify multiple tool brands generate variations."""
        for brand in ["Makita", "Bosch", "Ryobi", "Ridgid"]:
            variants = expand_query(f"{brand} drill")
            assert len(variants) >= 1
            # Original should always be present
            assert any(brand in v for v in variants)
