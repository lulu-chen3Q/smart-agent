import pytest
import pytest_asyncio
from sqlalchemy import text

from app.agents.supervisor import _INTENT_TO_AGENT, SupervisorAgent
from app.core.database import async_session_maker
from app.intent.multi_intent import are_independent
from app.models.state import make_agent_state
from tests._llm import DeterministicChatModel


@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def _clear_routing_rules():
    async with async_session_maker() as session:
        conn = await session.connection()
        await conn.execute(text("DELETE FROM routing_rules"))
        await session.commit()
    yield


@pytest.fixture
def supervisor():
    return SupervisorAgent(llm=DeterministicChatModel())


@pytest.mark.asyncio
async def test_supervisor_single_intent(supervisor):
    state = make_agent_state(
        question="运费怎么算",
        intent_result={"primary_intent": "POLICY"},
        slots={},
    )
    result = await supervisor.process(state)
    assert result["response"] == ""
    updated = result["updated_state"]
    assert updated["next_agent"] == "policy_agent"
    assert updated["execution_mode"] == "serial"
    assert "policy_agent" in updated["pending_agent_results"]


@pytest.mark.asyncio
async def test_supervisor_carts_intent(supervisor):
    state = make_agent_state(
        question="帮我加购物车",
        intent_result={"primary_intent": "CART"},
        slots={},
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["next_agent"] == "cart"
    assert "cart" in updated["pending_agent_results"]


@pytest.mark.asyncio
async def test_supervisor_product_intent(supervisor):
    state = make_agent_state(
        question="有没有手机壳",
        intent_result={"primary_intent": "PRODUCT"},
        slots={},
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["next_agent"] == "product"
    assert "product" in updated["pending_agent_results"]


@pytest.mark.asyncio
async def test_supervisor_parallel_independent_intents(supervisor):
    state = make_agent_state(
        question="查订单顺便问下退货政策",
        intent_result={"primary_intent": "ORDER"},
        slots={
            "pending_intents": [
                {"primary_intent": "POLICY"},
            ]
        },
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["execution_mode"] == "parallel"
    assert "order_agent" in updated["pending_agent_results"]
    assert "policy_agent" in updated["pending_agent_results"]


@pytest.mark.asyncio
async def test_supervisor_serial_dependent_intents(supervisor):
    state = make_agent_state(
        question="下单然后支付",
        intent_result={"primary_intent": "CART"},
        slots={
            "pending_intents": [
                {"primary_intent": "PAYMENT"},
            ]
        },
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["execution_mode"] == "serial"
    assert updated["next_agent"] == "cart"
    assert "cart" in updated["pending_agent_results"]
    assert "payment" in updated["pending_agent_results"]


def test_intent_mappings_complete():
    assert _INTENT_TO_AGENT["PRODUCT"] == "product"
    assert _INTENT_TO_AGENT["CART"] == "cart"
    assert _INTENT_TO_AGENT["ORDER"] == "order_agent"
    assert _INTENT_TO_AGENT["POLICY"] == "policy_agent"


def test_are_independent():
    assert are_independent("ORDER", "POLICY") is True
    assert are_independent("PRODUCT", "POLICY") is True
    assert are_independent("CART", "PAYMENT") is False


@pytest.mark.asyncio
async def test_supervisor_routes_with_enum_value(supervisor):
    """Regression: str(IntentCategory.ORDER) returns 'IntentCategory.ORDER'.
    Ensure routing works when primary_intent is an enum instance."""
    from app.intent.models import IntentCategory

    state = make_agent_state(
        question="查询订单",
        intent_result={"primary_intent": IntentCategory.ORDER},
        slots={},
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["next_agent"] == "order_agent"
    assert are_independent("ORDER", "ORDER") is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("intent", "question"),
    [
        ("OTHER", "推荐运动服"),
        ("POLICY", "有没有速干运动衫"),
        ("PROMOTION", "帮我选购一件运动服"),
    ],
)
async def test_supervisor_overrides_misrouted_shopping_to_product(supervisor, intent, question):
    """Shopping questions mislabeled as OTHER/POLICY/PROMOTION must go to product."""
    state = make_agent_state(
        question=question,
        intent_result={"primary_intent": intent},
        slots={},
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["next_agent"] == "product"
    assert "product" in updated["pending_agent_results"]


@pytest.mark.asyncio
async def test_supervisor_disabled_product_does_not_fallback_to_policy(supervisor, monkeypatch):
    """Domain agent outage must not silently answer via policy RAG."""

    async def _enabled(name: str) -> bool:
        return name != "product"

    monkeypatch.setattr("app.agents.config_loader.is_agent_enabled", _enabled)

    state = make_agent_state(
        question="推荐运动服",
        intent_result={"primary_intent": "PRODUCT"},
        slots={},
    )
    result = await supervisor.process(state)
    updated = result["updated_state"]
    assert updated["next_agent"] is None
    assert "暂不可用" in result["response"]
    assert updated.get("answer") == result["response"]
    assert updated.get("supervisor_reasoning") == "product_disabled_no_policy_fallback"
