# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

## 1. 요청이 지나가는 길

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | 판매 중 상품 조회(정렬), 종류 선택이 있으면 거름, 종류 필터(`category_nav`)를 넘김 |
| 공통 | `catalog/context_processors.py:6-13` | 회원 등급 · 장바구니 수. 세션이 서명 쿠키라 DB 쿼리가 없다(`bakery/settings.py:31`) |
| 템플릿 | `templates/catalog/product_list.html:17-31` | 상품마다 한 줄. 여기서 관계를 읽는 속성을 부른다 |
| 모델 | `catalog/models.py:51-72` | `ingredient_names` · `stock_total` · `rating_summary`가 부를 때마다 쿼리를 낸다 |

## 2. 원인 — 상품 한 줄마다 쿼리 5개 (N+1)

| 쿼리 | 부르는 곳 | 왜 새 쿼리가 나가나 |
|---|---|---|
| 종류 이름 1개 | `product_list.html:20` `product.category.name` | 뷰(`views.py:29`)에 `select_related`가 없다 |
| 재료 1개 | `product_list.html:23` | `models.py:54` `self.ingredients.order_by("name")` |
| 재고 합 1개 | `product_list.html:24` (`with`라 한 번) | `models.py:62` `filter(...).aggregate(...)` |
| 별점 2개 | `product_list.html:27` — `class` 판단에 한 번, 글자 출력에 한 번 | `models.py:68` `aggregate`, 결과를 기억하지 않는 `property` |

### 코드로 센 수와 잰 수

고정 쿼리: 상품 목록 1(`views.py:29`, `products|length`와 반복문이 결과를 함께 쓴다) + 종류 필터 1(`views.py:11`) + 종류를 고른 때만 종류 찾기 1(`views.py:33`).

| 화면 | 상품 수 N | 계산 | 계산값 | 잰 값 |
|---|---|---|---|---|
| 케이크 | 20 | 5×20 + 3 | 103 | 103 |
| 식빵·하드빵 | 120 | 5×120 + 3 | 603 | 603 |
| 전체 | 600 | 5×600 + 2 | 3,002 | 3,002 |

세 값이 모두 같다. 쿼리 종류별 개수를 따로 재지는 않았고, 합계가 맞는 것으로 확인했다.

## 3. 고치는 방법 두 가지

화면 값을 그대로 두려면 두 방법 모두 별점 반올림(`ROUND_HALF_UP`)은 Python에 남긴다.

`views.py`만 고쳐서는 안 된다. 세 속성이 `order_by` · `filter` · `aggregate`를 새로 불러 미리 읽어 둔 결과를 쓰지 않는다. 그래서 두 방법 모두 파일 2개다.

| | A. 관계를 미리 읽기 (추천) | B. DB에서 합계를 붙여 오기 |
|---|---|---|
| `views.py` | `select_related("category")` + `prefetch_related`(재료, 재고와 매장, 리뷰) | `select_related("category")` + 재고 합 · 별점 합 · 리뷰 수 서브쿼리 `annotate`, 재료는 `prefetch_related` |
| `models.py` | 세 속성이 `.all()` 결과를 Python에서 정렬 · 거르기 · 합산 | 세 속성이 붙여 온 값이 있으면 쓰고, 없으면(상세 화면) 지금처럼 조회 |
| 바꾸는 파일 | 2개 | 2개 |
| 쿼리 수(계산) | 전체 5개, 종류 선택 6개 | 전체 3개, 종류 선택 4개 |
| 주의점 | 재고 · 리뷰 행을 모두 메모리로 읽는다(seed 분포로 어림하면 전체 목록에서 각각 2~3천 행) | 재고와 리뷰를 JOIN하면 합계가 부풀려진다(서브쿼리 필수). 속성에 계산 경로가 둘 생긴다 |

파일 수는 같다. A를 추천한다: 계산 경로가 하나라 목록과 상세가 같은 코드를 쓰고, 합계가 부풀려지는 실수가 생기지 않는다. 쿼리 수는 상품 수와 무관해지고 재현 조건(8개 이하) 안이다.

### A를 적용할 때 지킬 것

- 재료: `self.ingredients.all()`을 읽어 `sorted`로 이름순 정렬한다(R3).
- 재고: `self.stocks.all()` 중 `store.is_open`인 것만 더한다(R4). 뷰에서 매장까지 함께 읽어야 한다.
- 별점: `self.reviews.all()` 중 숨김이 아닌 것만 쓴다(R5). 반올림 코드는 그대로 둔다.
- 템플릿은 바꾸지 않는다. 별점을 두 번 불러도 쿼리는 늘지 않는다.
- 페이지 나누기 · 캐시는 쓰지 않는다(제약 1 · 2).

## 4. 영향 범위

- 함께 영향받는 화면: **상품 상세** `/products/<slug>/`의 리뷰 머리 별점(`product_detail.html:21`이 `rating_summary`를 쓴다).
- `ingredient_names` · `stock_total`은 목록에서만 쓴다. 상세의 재료 · 매장 재고는 `shop_views.py:24-25`가 따로 조회한다.
- `category_nav`는 홈과 함께 쓰지만 바꾸지 않는다.
- 기능별 표는 `harness/CONTRACT-1.md` 「영향 범위」.

### 체크리스트(`notes/keep-1.md`)에 없는 기능

지금 체크리스트에는 「품절」(R4) 하나만 있다. 더할 것:

- 판매 중인 상품만 보인다(R1)
- 종류 순서, 상품명 가나다순(R2)
- 주요 재료 3개까지와 「외 N개」(R3)
- 영업 중인 매장 재고만 더한다(R4의 나머지)
- 목록의 별점과 리뷰 수, 「리뷰 없음」(R5)
- 상품 상세의 별점(R5) — 다른 화면
- 상품명을 누르면 상세로 간다(R6)
- 재고 · 리뷰 변경이 바로 보인다(R7)
- 종류 필터와 선택 표시, 종류 · 정가 칸, 상품 수, 골드 회원가 칸(검증 기준에 번호가 없는 새 기능)

## 5. 건드리지 않을 파일

`templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/templatetags/` · `catalog/context_processors.py` · `reservations/` 전체 · seed · `bakery/diagnostics.py` · `harness/`의 `.py`

## 6. 테스트를 만들 때 알아 둘 것

- 뮤테이션 `closed-store-stock`은 `models.py`의 `store__is_open=True` 글자를 찾는다. A로 고치면 이 줄이 없어져 고친 뒤에는 「적용할 수 없음」이 된다. 뮤테이션 확인은 고치기 전(3단계)에 한다.
