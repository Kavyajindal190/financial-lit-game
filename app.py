\
import json
import streamlit as st
from pydantic import ValidationError
from engine import ScenarioEngine, Player, Scores, Scenario, ScenarioResult

st.set_page_config(page_title="MoneyMoves: AI Financial Literacy Game", page_icon="💸", layout="centered")

# --------------- Sidebar Settings ---------------
with st.sidebar:
    st.title("⚙️ Settings")
    engine_choice = st.radio("Scenario Engine", ["Deterministic (offline)", "OpenAI (if configured)"], index=0)
    currency_symbol = st.text_input("Currency symbol", value="₹", help="Set to $, €, etc.")
    st.caption("Tip: OpenAI mode requires `OPENAI_API_KEY` env var and the `openai` package installed.")

# --------------- Session State ---------------
if "player" not in st.session_state:
    st.session_state.player = None
if "scores" not in st.session_state:
    st.session_state.scores = Scores(wealth=50, risk=50, literacy=50)
if "scenario" not in st.session_state:
    st.session_state.scenario = None
if "turn_index" not in st.session_state:
    st.session_state.turn_index = 0
if "history" not in st.session_state:
    st.session_state.history = []
if "show_feedback" not in st.session_state:
    st.session_state.show_feedback = False
if "last_result" not in st.session_state:
    st.session_state.last_result = None

# --------------- Header ---------------
st.title("MoneyMoves 🎮💸")
st.subheader("Play to level up your real-world money skills.")
st.divider()

# --------------- Onboarding Form ---------------
if st.session_state.player is None:
    st.info("Welcome! Let's set up your player profile.", icon="👋")
    with st.form("onboard"):
        name = st.text_input("Your name")
        persona = st.selectbox("Choose your persona", ["student", "employee", "businessman"])
        cash = st.number_input("Cash on hand (approx.)", min_value=0, value=20000, step=500)
        submitted = st.form_submit_button("Start Game ▶️")
        if submitted:
            try:
                player = Player(name=name.strip(), persona=persona, cash_on_hand=int(cash))
                st.session_state.player = player
                st.session_state.scores = Scores(wealth=50, risk=50, literacy=50)
                st.session_state.turn_index = 0
                st.session_state.history = []
                st.rerun()
            except ValidationError as e:
                st.error(str(e))
else:
    player = st.session_state.player
    scores = st.session_state.scores

    # Engine init
    adapter_key = "openai" if engine_choice.startswith("OpenAI") else "deterministic"
    engine = ScenarioEngine(adapter=adapter_key, currency_symbol=currency_symbol)

    # Scores display
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Wealth", scores.wealth)
        st.progress(scores.wealth/100.0, "Wealth")
    with c2:
        st.metric("Risk (lower is safer → positive delta)", scores.risk)
        st.progress(scores.risk/100.0, "Risk")
    with c3:
        st.metric("Literacy", scores.literacy)
        st.progress(scores.literacy/100.0, "Literacy")

    st.caption("Each choice changes scores by −15..+15. Positive **Risk** delta means risk reduced.")

    # Generate scenario if needed
    if st.session_state.scenario is None:
        try:
            scn = engine.generate(player, scores, st.session_state.turn_index)
            st.session_state.scenario = scn
        except ValidationError as e:
            st.error("Scenario validation failed.")
            st.code(str(e))
            st.stop()

    scenario: Scenario = st.session_state.scenario

    st.write("---")
    st.write(f"**Scenario #{st.session_state.turn_index + 1}** — Persona: `{scenario.persona}` — Cash: **{currency_symbol}{scenario.cash_on_hand:,}**")
    st.write(scenario.narrative)
    with st.expander("Concept tags"):
        st.write(", ".join(scenario.concept_tags))

    # Check if we should show feedback
    if st.session_state.show_feedback and st.session_state.last_result:
        # Show feedback screen
        result = st.session_state.last_result
        
        with st.container(border=True):
            st.subheader("📊 Choice Analysis & Impact")
            
            # Overall assessment
            st.markdown(f"### {result.feedback.get('summary','')}")
            st.markdown(f"**Analysis:** {result.feedback.get('why_good_or_bad','')}")
            
            # Score impacts with detailed explanations
            st.markdown("### 📈 How Your Choice Affects Your Scores")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown("#### 💰 Wealth Impact")
                st.markdown(result.feedback.get('wealth_impact', ''))
                d = result.applied_deltas
                st.metric("Change", f"{d.get('wealth',0):+d}", delta=f"{d.get('wealth',0):+d}")
            
            with col2:
                st.markdown("#### 🛡️ Risk Impact")
                st.markdown(result.feedback.get('risk_impact', ''))
                st.metric("Change", f"{d.get('risk',0):+d}", delta=f"{d.get('risk',0):+d}")
            
            with col3:
                st.markdown("#### 📚 Literacy Impact")
                st.markdown(result.feedback.get('literacy_impact', ''))
                st.metric("Change", f"{d.get('literacy',0):+d}", delta=f"{d.get('literacy',0):+d}")
            
            # Choice rationale and suggestions
            st.markdown("### 💡 Your Reasoning & Learning")
            st.markdown(result.feedback.get('choice_rationale', ''))
            
            st.markdown("### 🎯 Better Alternatives")
            st.markdown(result.feedback.get('better_alternative_hint', ''))

        # UI hints
        if result.ui_hints.get("confetti"):
            st.balloons()
        st.toast(result.ui_hints.get("toast", "Move recorded"), icon="✅")
        
        # Continue button
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("➡️ Continue to Next Scenario", type="primary", use_container_width=True):
                # Prepare next scenario
                st.session_state.turn_index += 1
                # Carry over cash if negative wealth move (toy example)
                carry = result.next_scenario_seed.get("carry_over_cash_on_hand", scenario.cash_on_hand)
                st.session_state.player = Player(name=player.name, persona=player.persona, cash_on_hand=int(carry))
                st.session_state.scenario = None
                st.session_state.show_feedback = False
                st.session_state.last_result = None
                st.rerun()
        
        # Don't show choice selection when showing feedback
        st.stop()

    # Choice selection (only shown when not showing feedback)
    st.subheader("Your move")
    choice_labels = {ch.choice_id: f"{ch.choice_id}. {ch.label} — {ch.details}" for ch in scenario.choices}
    selected = st.radio("Pick one:", list(choice_labels.keys()), format_func=lambda k: choice_labels[k], index=0)

    if st.button("Lock Choice ✅"):
        try:
            result: ScenarioResult = engine.apply(scenario, selected, scores)
        except ValidationError as e:
            st.error("Result validation failed.")
            st.code(str(e))
            st.stop()

        st.session_state.history.append({
            "scenario_id": scenario.scenario_id,
            "choice_id": selected,
            "applied_deltas": result.applied_deltas,
            "updated_scores": result.updated_scores.model_dump(),
            "feedback": result.feedback
        })

        st.session_state.scores = result.updated_scores
        st.session_state.last_result = result
        st.session_state.show_feedback = True
        st.rerun()

    # Footer controls
    st.write("---")
    colA, colB, colC = st.columns(3)
    with colA:
        if st.button("🔁 New scenario (same turn)"):
            st.session_state.scenario = None
            st.session_state.show_feedback = False
            st.session_state.last_result = None
            st.rerun()
    with colB:
        if st.button("➡️ Skip turn (no change)"):
            st.session_state.turn_index += 1
            st.session_state.scenario = None
            st.session_state.show_feedback = False
            st.session_state.last_result = None
            st.rerun()
    with colC:
        if st.button("🔄 Reset game"):
            st.session_state.player = None
            st.session_state.scores = Scores(wealth=50, risk=50, literacy=50)
            st.session_state.scenario = None
            st.session_state.turn_index = 0
            st.session_state.history = []
            st.session_state.show_feedback = False
            st.session_state.last_result = None
            st.rerun()

    # History
    if st.session_state.history:
        st.write("---")
        st.subheader("Session History")
        for i, h in enumerate(st.session_state.history[::-1], start=1):
            with st.expander(f"Turn {len(st.session_state.history)-i+1}: {h['scenario_id']} — Choice {h['choice_id']}"):
                st.json(h)
