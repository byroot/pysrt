from unittest import TestCase

from pysrt import SubRipFile, SubRipItem, SubRipTime


class StringTimeTest(TestCase):
    def test_slice_with_string_components(self):
        items = SubRipFile([SubRipItem(start=682000), SubRipItem(start=682001)])
        result = items.slice(starts_after={'minutes': '11', 'seconds': '22'})
        self.assertEqual(list(result), [items[1]])

    def test_mixed_components(self):
        value = SubRipTime('01', 2, '03', '004')
        self.assertEqual(value.ordinal, 3723004)
        self.assertEqual(SubRipTime('0', seconds=1.5).ordinal, 1500)

    def test_invalid_component(self):
        self.assertRaises(ValueError, SubRipTime, minutes='oops')
