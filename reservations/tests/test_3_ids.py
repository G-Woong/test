"""고유 ID 검사(reservations): 매핑과 테스트 주석이 어긋나지 않았는지 본다. 로직은 catalog/tests/ids.py."""

from django.test import SimpleTestCase

from catalog.tests import ids


class FeatureIds(SimpleTestCase):
    def test_ids_map_matches_tests(self):
        self.assertEqual(ids.check_app("reservations"), [])
