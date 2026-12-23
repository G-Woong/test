"""고유 ID 검사(catalog): 매핑과 테스트 주석이 어긋나지 않았는지, 검사 로직이 어긋남을 잡는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids

LABEL = "catalog.tests.test_2_features.Sample.test_p4_banner"
FEATURE = "헤더 배너의 할인율은 실제로 적용하는 할인율과 같다"
ROW = f"| F-PRICING-004 | {FEATURE} | `x.py:f` | T-PRICING-004-FUNC-001 → `{LABEL}` | 2:P4 |"
COMMENT = f"기능: {FEATURE} (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001"


class FeatureIds(SimpleTestCase):
    def test_ids_map_matches_tests(self):
        self.assertEqual(ids.check_app("catalog"), [])

    def test_ids_checker_accepts_matching_row_and_empty_row(self):
        empty = "| F-PRICING-001 | 아직 테스트가 없는 기능 | `x.py:f` |  | 2:P1 |"
        self.assertEqual(ids.check(f"{ROW}\n{empty}", {LABEL: COMMENT}, "catalog"), [])

    def test_ids_checker_reports_broken_cases(self):
        cases = {
            "기능 ID 형식이 틀림": (ROW.replace("F-PRICING-004", "F-PRICE-4"), COMMENT),
            "기능 ID 중복": (f"{ROW}\n| F-PRICING-004 | 다른 기능 | `x.py:f` |  | 2:P1 |", COMMENT),
            "테스트 ID 형식이 틀림": (ROW.replace("FUNC-001", "UNIT-001"), COMMENT),
            "매핑의 테스트가 파일에 없음": (ROW.replace("test_p4_banner", "test_p4_gone"), COMMENT),
            "주석과 매핑의 ID가 다름": (ROW, COMMENT.replace("FUNC-001", "FUNC-002")),
            "주석의 기능 이름이 매핑과 다름": (ROW, COMMENT.replace("실제로", "")),
        }
        for message, (row, comment) in cases.items():
            with self.subTest(message=message):
                errors = ids.check(row, {LABEL: comment}, "catalog")
                self.assertTrue(any(message in error for error in errors), errors)
