"""ID 검사 공통 로직: notes/FEATURE_MAP.md와 테스트 주석의 고유 ID를 맞춰 본다(CLAUDE.md 「이름 규칙 · 고유 ID」).

테스트 파일은 불러오지 않고 글자로 읽는다. 문제마다 test_N_ids.py가 자기 앱의 테스트 폴더를 검사한다.
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = APP / "notes" / "FEATURE_MAP.md"

DOMAIN = "(?:CATALOG|PRICING|PICKUP|COMMON)"
FEATURE_ID = re.compile(rf"F-({DOMAIN})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({DOMAIN})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})")
ANY_ID = re.compile(r"(?<![\w-])[FT]-[A-Z]+-[\w-]+")  # 형식이 틀린 ID도 걸리게 넓게 잡는다
MAPPED_TEST = re.compile(r"(\S+)\s*→\s*`([\w.]+)`")
# 문제 1의 테스트는 ID 규칙 전에 베이스라인으로 고정해, 주석에 ID가 없어도 된다
FIRST_PROBLEM_WITH_IDS = 2


def map_rows(text):
    """매핑 표의 행: (기능 ID, 기능, 테스트 칸)."""
    rows = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 5 and cells[0].startswith("F-"):
            rows.append((cells[0], cells[1], cells[3]))
    return rows


def file_tests(source, module):
    """{테스트 라벨: 바로 위 주석} — 파일의 클래스마다 test_ 메서드를 읽는다."""
    lines = source.splitlines()
    found = {}
    for node in ast.parse(source).body:
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not (isinstance(item, ast.FunctionDef) and item.name.startswith("test_")):
                continue
            index = min([item.lineno, *(d.lineno for d in item.decorator_list)]) - 2
            comment = []
            while index >= 0 and lines[index].strip().startswith("#"):
                comment.insert(0, lines[index].strip().lstrip("# "))
                index -= 1
            found[f"{module}.{node.name}.{item.name}"] = " ".join(comment)
    return found


def read_tests():
    """두 앱의 test_N_*.py에 있는 테스트 전부. ids 검사 파일 자신은 뺀다."""
    found = {}
    for app in ("catalog", "reservations"):
        for file in sorted((APP / app / "tests").glob("test_[0-9]_*.py")):
            if not file.stem.endswith("_ids"):
                found.update(file_tests(file.read_text(encoding="utf-8"), f"{app}.tests.{file.stem}"))
    return found


def duplicates(values):
    seen, twice = set(), []
    for value in values:
        if value in seen:
            twice.append(value)
        seen.add(value)
    return twice


def check(map_text, tests, app):
    """어긋난 곳을 한 줄씩 돌려준다. 비어 있으면 통과.

    map_text: 매핑 파일 글, tests: {라벨: 주석}, app: 주석을 검사할 앱("catalog" · "reservations").
    """
    errors = []
    rows = map_rows(map_text)
    if not rows:
        return ["매핑에 기능 행이 없다"]

    for feature_id, _, _ in rows:
        if not FEATURE_ID.fullmatch(feature_id):
            errors.append(f"기능 ID 형식이 틀림: {feature_id}")
    errors += [f"기능 ID 중복: {value}" for value in duplicates([row[0] for row in rows])]

    mapped = {}  # 라벨 → (테스트 ID, 기능 ID, 기능)
    test_ids = []
    for feature_id, feature, cell in rows:
        if not cell:  # 아직 테스트를 만들기 전인 기능
            continue
        pairs = MAPPED_TEST.findall(cell)
        if not pairs:
            errors.append(f"테스트 칸을 읽지 못함(「ID → `라벨`」 꼴이어야 함): {feature_id}")
        for test_id, label in pairs:
            test_ids.append(test_id)
            match = TEST_ID.fullmatch(test_id)
            if not match:
                errors.append(f"테스트 ID 형식이 틀림: {test_id}")
            elif f"F-{match[1]}-{match[2]}" != feature_id:
                errors.append(f"테스트 ID가 기능 ID와 다름: {test_id} (행: {feature_id})")
            if label in mapped:
                errors.append(f"테스트가 매핑에 두 번 적힘: {label}")
            mapped[label] = (test_id, feature_id, feature)
            if label.startswith(f"{app}.") and label not in tests:
                errors.append(f"매핑의 테스트가 파일에 없음: {label}")
    errors += [f"테스트 ID 중복: {value}" for value in duplicates(test_ids)]

    comment_ids = []
    for label, comment in tests.items():
        if not label.startswith(f"{app}."):
            continue
        ids = ANY_ID.findall(comment)
        features = [value for value in ids if value.startswith("F-")]
        own = [value for value in ids if value.startswith("T-")]
        comment_ids += own
        errors += [f"주석의 ID 형식이 틀림: {v} ({label})" for v in features if not FEATURE_ID.fullmatch(v)]
        errors += [f"주석의 ID 형식이 틀림: {v} ({label})" for v in own if not TEST_ID.fullmatch(v)]
        problem = int(label.split(".")[2].split("_")[1])  # catalog.tests.test_2_features.… → 2
        if not ids and problem < FIRST_PROBLEM_WITH_IDS:
            continue
        if label not in mapped:
            errors.append(f"테스트가 매핑에 없음: {label}")
            continue
        test_id, feature_id, feature = mapped[label]
        if features != [feature_id] or own != [test_id]:
            errors.append(f"주석과 매핑의 ID가 다름: {label} (매핑: {feature_id} · {test_id}, 주석: {' · '.join(ids) or '없음'})")
        if feature not in comment:
            errors.append(f"주석의 기능 이름이 매핑과 다름: {label} (매핑: {feature})")
    errors += [f"주석의 테스트 ID 중복: {value}" for value in duplicates(comment_ids)]
    return errors


def check_app(app):
    return check(MAP.read_text(encoding="utf-8"), read_tests(), app)
