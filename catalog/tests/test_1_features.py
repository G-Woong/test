"""문제 1 회귀 테스트: 상품 목록을 고치기 전후에 모두 통과해야 한다(harness/CONTRACT-1.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면에 보이는 글자만 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatures(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)

    def column(self, col, url="/products/"):
        return {row["name"]: row[col] for row in self.rows(url)}

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        return " ".join(RATING_HEAD.search(html).group(1).split())

    def make_rating_products(self):
        cake = make_category("케이크", "cake")
        # 4+4+5+4 = 17, 17/4 = 4.25 → 4.3 (숨김 1점은 뺀다)
        half_up = make_product("가 케이크", cake, reviews=[4, 4, 5, 4, (1, True)])
        none = make_product("나 케이크", cake)
        single = make_product("다 케이크", cake, reviews=[5])
        # 4점 19개 + 5점 6개 = 106, 106/25 = 4.24 → 4.2
        below_half = make_product("라 케이크", cake, reviews=[4] * 19 + [5] * 6)
        hidden_only = make_product("마 케이크", cake, reviews=[(5, True)])
        return [
            (half_up, "4.3 (4)"),
            (none, "리뷰 없음"),
            (single, "5.0 (1)"),
            (below_half, "4.2 (25)"),
            (hidden_only, "리뷰 없음"),
        ]

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake")
        for name in ["가", "나", "다", "라", "마"]:
            make_product(f"{name} 케이크", cake)
        make_product("단종 케이크", cake, is_active=False)

        html = self.client.get("/products/").content.decode("utf-8")

        self.assertEqual(names(read_rows(html)), ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"])
        self.assertIn('id="row-count">5개<', html)

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_then_name_order(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_and_limited(self):
        cake = make_category("케이크", "cake")
        make_product("가 케이크", cake, ingredients=["호두", "버터", "밀가루"])
        make_product("나 케이크", cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        make_product("다 케이크", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        self.assertEqual(
            self.column("ingredients"),
            {
                "가 케이크": "밀가루, 버터, 호두",
                "나 케이크": "달걀, 밀가루, 버터 외 1개",
                "다 케이크": "달걀, 밀가루, 버터 외 2개",
            },
        )

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_open_stores_only(self):
        cake = make_category("케이크", "cake")
        main, gangnam = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰를 함께 둔다: 재고와 리뷰를 한 번에 JOIN해 더하면 합계가 부풀려진다
        make_product("가 케이크", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[5, 4, 3])
        make_product("나 케이크", cake, stocks=[(closed, 5)])
        make_product("다 케이크", cake, stocks=[(main, 0)])
        make_product("라 케이크", cake, stocks=[(main, 1)])
        make_product("마 케이크", cake)

        self.assertEqual(
            self.column("stock"),
            {"가 케이크": "7개", "나 케이크": "품절", "다 케이크": "품절", "라 케이크": "1개", "마 케이크": "품절"},
        )

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_list(self):
        expected = self.make_rating_products()

        self.assertEqual(self.column("rating"), {product.name: rating for product, rating in expected})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_detail(self):
        for product, rating in self.make_rating_products():
            with self.subTest(product=product.name):
                self.assertEqual(self.detail_rating(product), rating)

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("호두 케이크", cake, slug="cake-002")
        make_product("녹차 케이크", cake, slug="cake-001")

        rows = by_name(self.rows())

        for name, slug in [("녹차 케이크", "cake-001"), ("호두 케이크", "cake-002")]:
            self.assertEqual(rows[name]["href"], f"/products/{slug}/")
            self.assertContains(self.client.get(rows[name]["href"]), f'<h1 id="product-name">{name}</h1>', html=True)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_visible_on_next_request(self):
        cake = make_category("케이크", "cake")
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("가 케이크", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        before = self.rows()[0]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"))
        self.assertEqual(self.detail_rating(product), "4.0 (1)")

        Stock.objects.filter(product=product, store=main).update(quantity=8)
        added = Review.objects.create(product=product, rating=5)

        after = self.rows()[0]
        self.assertEqual((after["stock"], after["rating"]), ("12개", "4.5 (2)"))
        self.assertEqual(self.detail_rating(product), "4.5 (2)")

        Review.objects.filter(pk=added.pk).update(is_hidden=True)

        self.assertEqual(self.rows()[0]["rating"], "4.0 (1)")
        self.assertEqual(self.detail_rating(product), "4.0 (1)")

    # 종류를 고르면 그 종류만 보이고, 종류 필터 · 종류 · 정가 · 상품 수가 맞게 보인다
    def test_r8_category_filter_and_columns(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("녹차 롤", cake, price=4350)
        make_product("호두 롤", cake, price=12000)
        make_product("단종 롤", cake, is_active=False)
        make_product("우유 식빵", bread, price=5000)

        html = self.client.get("/products/?category=cake").content.decode("utf-8")
        rows = read_rows(html)

        self.assertEqual(
            [(row["name"], row["category"], row["price"]) for row in rows],
            [("녹차 롤", "케이크", "4,350원"), ("호두 롤", "케이크", "12,000원")],
        )
        self.assertIn('id="row-count">2개<', html)
        self.assertIn('href="/products/?category=cake" class="on">케이크 (2)</a>', html)
        self.assertIn('href="/products/?category=bread" class="">식빵 (1)</a>', html)
        self.assertIn('href="/products/" class="">전체</a>', html)

    # 골드 회원이면 목록에 회원가 칸이 보인다
    def test_r9_member_price_column(self):
        cake = make_category("케이크", "cake")
        make_product("호두 케이크", cake, price=4350)

        self.assertNotIn("member_price", self.rows()[0])

        self.client.post("/member/tier/", {"tier": "gold"})

        row = self.rows()[0]
        # 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910 (docs/rules-2.md P2)
        self.assertEqual((row["price"], row["member_price"]), ("4,350원", "3,910원"))
