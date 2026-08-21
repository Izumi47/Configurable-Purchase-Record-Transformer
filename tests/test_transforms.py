import unittest

from purchase_transformer.transforms import (
    pad_segment,
    resolve_account_segments,
    transform_segment_2,
)


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "padding": {"length": 6, "char": "0", "side": "left"},
            "supplier": {"prefix": "", "apply_prefix": False},
            "segment_rules": {
                "override_keyword": "capital",
                "override_segment": "project",
                "primary_source_segments": ["special"],
                "primary_target_segment": "general",
                "general_source_segments": ["general"],
                "project_source_segments": ["project"],
                "segment_3_source_segments": ["general"],
            },
        }

    def test_padding_is_configurable(self):
        self.assertEqual(pad_segment("42", self.config), "000042")

    def test_primary_lookup_can_change_effective_segment(self):
        result = transform_segment_2(
            "special",
            "source-key",
            {
                "segment_2_primary": {"source-key": "target-key"},
            },
            self.config,
        )
        self.assertEqual(result, ("target-key", "general"))

    def test_account_segments_use_configured_rules(self):
        result = resolve_account_segments(
            "general",
            "source-segment-2",
            "source-segment-3",
            "42",
            "source-product",
            "capital category",
            {
                "segment_2_project": {"source-segment-2": "project-value"},
                "segment_3": {"source-segment-3": "segment-3-value"},
                "account": {"42": "7"},
                "product": {"source-product": "product-value"},
            },
            self.config,
        )
        self.assertEqual(
            result,
            ("project", "project-value", "", "000007", "product-value"),
        )


if __name__ == "__main__":
    unittest.main()
