import pytest

from app.agents.routing_guards import looks_like_product_query


@pytest.mark.parametrize(
    "question",
    [
        "推荐运动服",
        "有没有速干运动衫",
        "帮我选购一件外套",
        "这款商品多少钱",
    ],
)
def test_looks_like_product_query_true(question: str) -> None:
    assert looks_like_product_query(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "退货政策是什么",
        "运费怎么算",
        "七天无理由怎么退",
        "售后保修多久",
        "推荐运动服可以退货吗",  # mixed: has policy → not pure product
        "",
    ],
)
def test_looks_like_product_query_false(question: str) -> None:
    assert looks_like_product_query(question) is False
