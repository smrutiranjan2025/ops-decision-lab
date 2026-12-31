"""Run with: streamlit run app.py"""
import pandas as pd
import streamlit as st

from ops_lab.onboarding import SCENARIOS, Design, break_even_budget, summarise
from ops_lab.staffing import Demand, cheapest_staffing

st.set_page_config(page_title="Operations Decision Lab", layout="wide")
st.title("Operations Decision Lab")
onboarding_tab, staffing_tab = st.tabs(["Vendor onboarding", "Service staffing"])

with onboarding_tab:
    st.subheader("Which fix shortens vendor onboarding most?")
    controls, output = st.columns([1, 3])
    with controls:
        variability = st.slider("How unpredictable are the steps?", 0.0, 1.5, 0.6, 0.1,
                                help="Standard deviation divided by average. 0 means every step is on time.")
        target = st.number_input("Target lead time (days)", 5, 90, 30)
        vendors = st.number_input("Vendors per year", 1, 10_000, 120)
        delay_cost = st.number_input("Cost of one day's delay per vendor", 0, 100_000, 100)
        st.markdown("**Your own design**")
        custom = Design(st.slider("Rework rate", 0.0, 1.0, 0.3, 0.05),
                        st.checkbox("Parallel reviews", True),
                        st.slider("Fast-track share", 0.0, 1.0, 0.2, 0.05))
    rows = {name: summarise(d, target_days=target, variability=variability)
            for name, d in {**SCENARIOS, "Your design": custom}.items()}
    base = rows["Today"]["simulated_mean_days"]
    table = pd.DataFrame([{
        "Design": name, "Average days": r["simulated_mean_days"], "90% done within (days)": r["p90_days"],
        "On time (%)": r["on_time_pct"],
        "Most it can cost per year": break_even_budget(base - r["simulated_mean_days"], vendors, delay_cost),
    } for name, r in rows.items()]).set_index("Design")
    with output:
        best = min(list(SCENARIOS)[1:4], key=lambda n: rows[n]["simulated_mean_days"])
        a, b, c = st.columns(3)
        a.metric("Today", f"{base:.1f} days")
        b.metric("Best single fix", best)
        c.metric("Days saved", f"{base - rows[best]['simulated_mean_days']:.1f}")
        st.bar_chart(table["Average days"], horizontal=True, sort=False)
        st.dataframe(table.style.format("{:,.1f}"))
        st.caption("Step times are illustrative. Costs are in any currency you choose.")

with staffing_tab:
    st.subheader("How few staff still meet the waiting target?")
    controls, output = st.columns([1, 3])
    with controls:
        gap = st.number_input("Minutes between arrivals", 0.5, 60.0, 3.0, 0.5)
        service = st.number_input("Minutes to serve one customer", 0.5, 60.0, 4.0, 0.5)
        max_wait = st.number_input("Longest acceptable wait (minutes)", 0.0, 60.0, 5.0, 1.0)
        limit = st.slider("Share allowed to wait longer (%)", 1, 50, 10)
    staff, tried = cheapest_staffing(late_limit_pct=limit, days=60, max_wait=max_wait,
                                     demand=Demand(480, gap, service))
    with output:
        if staff is None:
            st.error("No level up to 12 staff meets this target.")
        else:
            st.metric("Staff needed", staff)
        st.dataframe(pd.DataFrame(tried).rename(columns={
            "staff": "Staff", "mean_wait": "Average wait (min)", "mean_wait_margin": "Margin (±)",
            "late_pct": "Waiting too long (%)", "late_pct_upper": "Cautious estimate (%)"}).round(1),
            hide_index=True)
        st.caption("Based on 60 simulated eight-hour days. The cautious estimate must meet the limit.")
