# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 어느 테스트를 먼저 돌릴지 여기서 찾는다. 규칙은 CLAUDE.md 「공통 규칙」, ID 형식은 「이름 규칙 · 고유 ID」를 따른다.

- 「공용」 = 모든 화면이 실행하는 코드. 이 표시가 있는 파일이 바뀌면 전부 돌린다.
- 테스트 칸의 이름은 `manage.py test` 뒤에 그대로 붙이는 라벨이다.
- 지금은 문제 1 기능만 있다. 문제 1의 테스트 파일은 베이스라인 뒤라 주석에 ID를 적지 않는다(ID는 이 표에만 있다).
- `F-PRICING-001` ~ `007`은 문제 2의 P1~P4 · C1 · G1 · G2 몫으로 비워 둔다.

## 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r1_only_active_products` | 1:R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r2_category_then_name_order` | 1:R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r3_ingredients_sorted_and_limited` | 1:R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r4_stock_open_stores_only` | 1:R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r5_rating_in_list` · T-CATALOG-005-FUNC-002 → `catalog.tests.test_1_features.ProductListFeatures.test_r5_rating_in_detail` | 1:R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/views.py:product_list` · `catalog/urls.py` 「공용」 · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r6_name_links_to_detail` | 1:R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-007-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r7_changes_visible_on_next_request` | 1:R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류만 보이고, 종류 필터 · 종류 · 정가 · 상품 수가 맞게 보인다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-008-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r8_category_filter_and_columns` | 1:R8 |
| F-PRICING-008 | 골드 회원이면 목록에 회원가 칸이 보인다 | `templates/catalog/product_list.html` · `catalog/views.py:product_list` · `catalog/templatetags/member.py:member_price` · `catalog/templatetags/bakery_format.py:won` · `catalog/shop_views.py:set_tier` · `catalog/context_processors.py:member` 「공용」 · `bakery/settings.py:MEMBER_DISCOUNT_RATES` 「공용」 | T-PRICING-008-FUNC-001 → `catalog.tests.test_1_features.ProductListFeatures.test_r9_member_price_column` | 1:R9 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-009-REG-001 → `catalog.tests.test_1_problem.ProductListQueryCount.test_g1_query_count_independent_of_products` | 1:G1 |

## 공용 코드

모든 화면이 실행한다. 바뀌면 전부 돌린다.

- `bakery/settings.py` 「공용」
- `bakery/urls.py` 「공용」 · `catalog/urls.py` 「공용」
- `catalog/context_processors.py` 「공용」
- `templates/base.html` 「공용」
- `templates/partials/header_extra.html` 「공용」 · `templates/partials/nav_extra.html` 「공용」
- `bakery/diagnostics.py` 「공용」(고치지 않는 파일)
