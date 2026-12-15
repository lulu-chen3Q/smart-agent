"""Shared routing heuristics to prevent cross-domain agent contamination."""

from __future__ import annotations

import re

_PRODUCT_SCOPE_RE = re.compile(
    r"(推荐|有没有|找一款|搜一下|买|选购|哪款好|运动服|运动衫|商品|多少钱|有货吗|库存)",
    re.IGNORECASE,
)
_POLICY_SCOPE_RE = re.compile(
    r"(政策|退货|退款|换货|运费|售后|保修|发票|规则|几天|七天|无理由)",
    re.IGNORECASE,
)


def looks_like_product_query(question: str) -> bool:
    """Return True when the question is clearly shopping/product, not policy."""
    q = (question or "").strip()
    if not q:
        return False
    has_product = bool(_PRODUCT_SCOPE_RE.search(q))
    has_policy = bool(_POLICY_SCOPE_RE.search(q))
    return has_product and not has_policy
