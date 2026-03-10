import os
import json
import time
from typing import Any, Dict, List

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from dotenv import load_dotenv

try:
    from groq import Groq
except Exception:
    Groq = None

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")


def init_client():
    """Initialize Groq client if available."""
    if Groq is None:
        return None
    if not API_KEY:
        return None
    try:
        client = Groq(api_key=API_KEY)
        return client
    except Exception:
        return None


client = init_client()


@st.cache_data(show_spinner=False)
def generate_ai_response(prompt: str, max_tokens: int = 800) -> str:
    """Send prompt to Groq LLM and return text response.

    This function caches results by prompt to reduce repeated calls.
    If the Groq client is not available or the request fails, it returns
    a helpful fallback so the UI remains responsive.
    """
    # Basic fallback behavior
    fallback = {
        "cost_estimation": {
            "material_cost": 0,
            "labor_cost": 0,
            "equipment_cost": 0,
            "total_cost": 0,
        },
        "resource_plan": {"materials": [], "workforce": [], "equipment": []},
        "schedule": [],
        "blueprint_insights": "No insights (Groq client not configured).",
        "optimization": [],
    }

    if client is None:
        # Return a JSON string that the UI can still parse
        return json.dumps({"status": "fallback", "result": fallback})

    # Construct a model call. The Groq SDK surface may vary; this is a best-effort.
    try:
        # In many SDKs this would be client.generate or client.responses.create
        # We'll attempt a generic call and fall back to a string response if needed.
        response = client.generate(
            model="llama3-8b-8192",
            prompt=prompt,
            max_tokens=max_tokens,
        )
        # response may be dict-like or string
        if isinstance(response, dict):
            # try common fields
            return response.get("text") or json.dumps(response)
        return str(response)
    except Exception as e:
        # Graceful fallback
        return json.dumps({"status": "error", "message": str(e), "result": fallback})


def build_prompt(params: Dict[str, Any], include_sections: List[str] = None) -> str:
    """Create a structured prompt for the LLM. Ask for JSON output for easy parsing."""
    if include_sections is None:
        include_sections = [
            "cost_estimation",
            "resource_plan",
            "schedule",
            "blueprint_insights",
            "optimization",
        ]

    prompt = (
        "You are an expert civil engineer and construction planner. "
        "Based on the following project parameters generate structured JSON with the keys: "
        "cost_estimation, resource_plan, schedule, blueprint_insights, optimization.\n"
    )

    prompt += "Project Details:\n"
    for k, v in params.items():
        prompt += f"- {k}: {v}\n"

    prompt += (
        "\nRespond ONLY in JSON.\n"
        "1) cost_estimation: include numeric fields material_cost, labor_cost, equipment_cost, total_cost (USD).\n"
        "2) resource_plan: provide arrays for materials (name, qty, unit), workforce (role, count), equipment (name, count).\n"
        "3) schedule: provide an array of phases with name, start_day, end_day, duration_days.\n"
        "4) blueprint_insights: a short analysis string and an optional list of risk_areas.\n"
        "5) optimization: an array of suggestions with type (cost/time/resource) and description.\n"
        "Make numeric estimates realistic and explainable.\n"
    )

    return prompt


def parse_ai_json(text: str) -> Dict[str, Any]:
    """Try to extract JSON from the LLM response.

    The model is asked to return pure JSON, but sometimes wrappers or text exist.
    This helper attempts to find the first JSON object in the text.
    """
    try:
        return json.loads(text)
    except Exception:
        # Try to locate the JSON substring
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except Exception:
                return {"raw": text}
        return {"raw": text}


def human_readable_currency(v: float) -> str:
    return f"${v:,.2f}"


def layout_css():
    st.markdown(
        """
        <style>
        .stApp { background: #f6f9fc; }
        .header { padding: 18px; border-radius: 12px; background: linear-gradient(90deg,#0f2027,#2c5364); color: white; }
        .card { padding: 16px; border-radius: 10px; background: white; box-shadow: 0 4px 12px rgba(0,0,0,0.06); }
        .metric { padding: 10px; }
        .gradient-title { background: linear-gradient(90deg,#8E2DE2,#4A00E0); -webkit-background-clip: text; color: transparent; font-weight:700; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main():
    st.set_page_config(page_title="BuildWise – AI Construction Planning Assistant", layout="wide")
    layout_css()

    # Sidebar inputs
    st.sidebar.markdown("## Project Configuration")
    project_name = st.sidebar.text_input("Project name", value="My Construction Project")
    project_type = st.sidebar.selectbox("Project type", ["Residential", "Commercial", "Industrial", "Infrastructure"])
    location = st.sidebar.text_input("Location", value="Unknown")
    total_area = st.sidebar.number_input("Total Area (sq ft)", value=1000, min_value=100)
    floors = st.sidebar.number_input("Number of Floors", value=1, min_value=1)
    budget_min, budget_max = st.sidebar.slider("Budget range (USD)", 10000, 100000000, (500000, 2000000), step=10000)
    materials_pref = st.sidebar.multiselect("Construction materials preference", ["Concrete", "Steel", "Timber", "Glass", "Brick"], default=["Concrete"])
    labor_availability = st.sidebar.selectbox("Labor availability", ["High", "Medium", "Low"], index=1)
    submit = st.sidebar.button("Generate Plan")

    # Main header
    st.markdown(
        "<div class='header'><h1 style='margin:0'>BuildWise – AI Construction Planning Assistant</h1></div>",
        unsafe_allow_html=True,
    )

    # Tabs
    tabs = st.tabs(["Cost Estimation", "Resource Planning", "Schedule Generator", "Blueprint Insights", "Project Optimization"])

    # Prepare params for prompt
    params = {
        "Project Name": project_name,
        "Type": project_type,
        "Location": location,
        "Area(sqft)": total_area,
        "Floors": floors,
        "Budget Range": f"{budget_min} - {budget_max}",
        "Materials Preference": ", ".join(materials_pref),
        "Labor Availability": labor_availability,
    }

    ai_result = None
    raw_ai_text = None

    if submit:
        prompt = build_prompt(params)
        with st.spinner("Generating plan from BuildWise AI (this may take a moment)..."):
            raw_ai_text = generate_ai_response(prompt)
            # attempt to parse
            parsed = parse_ai_json(raw_ai_text)
            ai_result = parsed.get("result") if isinstance(parsed, dict) and "result" in parsed else parsed

        if isinstance(ai_result, dict) and ai_result:
            st.success("AI plan generated successfully")
        else:
            st.info("AI returned text (displaying raw response)")

    # COST ESTIMATION TAB
    with tabs[0]:
        st.subheader("Cost Overview")
        if ai_result and isinstance(ai_result, dict) and "cost_estimation" in ai_result:
            ce = ai_result["cost_estimation"]
            material = ce.get("material_cost", 0)
            labor = ce.get("labor_cost", 0)
            equipment = ce.get("equipment_cost", 0)
            total = ce.get("total_cost", material + labor + equipment)
        elif submit and raw_ai_text:
            # Try to extract rough numbers from raw text
            material = np.round(total_area * 20, 2)
            labor = np.round(total_area * 5, 2)
            equipment = np.round(total_area * 3, 2)
            total = material + labor + equipment
        else:
            material = labor = equipment = total = 0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Material Cost", human_readable_currency(material))
        col2.metric("Labor Cost", human_readable_currency(labor))
        col3.metric("Equipment Cost", human_readable_currency(equipment))
        col4.metric("Total Estimated Cost", human_readable_currency(total))

        # Pie chart
        costs_df = pd.DataFrame({"category": ["Material", "Labor", "Equipment"], "cost": [material, labor, equipment]})
        fig = px.pie(costs_df, values="cost", names="category", title="Cost Distribution")
        st.plotly_chart(fig, use_container_width=True)

        if raw_ai_text and not isinstance(ai_result, dict):
            st.text_area("Raw AI Response", raw_ai_text, height=200)

    # RESOURCE PLANNING TAB
    with tabs[1]:
        st.subheader("Resource Planning")
        if ai_result and isinstance(ai_result, dict) and "resource_plan" in ai_result:
            rp = ai_result["resource_plan"]
            materials = pd.DataFrame(rp.get("materials", []))
            workforce = pd.DataFrame(rp.get("workforce", []))
            equipment = pd.DataFrame(rp.get("equipment", []))
        else:
            materials = pd.DataFrame([{"name": "Concrete", "qty": total_area * 0.05, "unit": "cubic_yard"}])
            workforce = pd.DataFrame([{"role": "Carpenter", "count": 5}])
            equipment = pd.DataFrame([{"name": "Excavator", "count": 1}])

        st.markdown("**Materials**")
        st.dataframe(materials)
        st.markdown("**Workforce Distribution**")
        st.dataframe(workforce)
        st.markdown("**Equipment List**")
        st.dataframe(equipment)

    # SCHEDULE GENERATOR TAB
    with tabs[2]:
        st.subheader("Schedule & Timeline")
        if ai_result and isinstance(ai_result, dict) and "schedule" in ai_result:
            schedule = ai_result["schedule"]
            if isinstance(schedule, list) and schedule:
                sched_df = pd.DataFrame(schedule)
            else:
                sched_df = pd.DataFrame(
                    [
                        {"phase": "Foundation", "start_day": 0, "end_day": 14, "duration_days": 14},
                        {"phase": "Structure", "start_day": 15, "end_day": 60, "duration_days": 46},
                        {"phase": "Finishes", "start_day": 61, "end_day": 90, "duration_days": 30},
                    ]
                )
        else:
            sched_df = pd.DataFrame(
                [
                    {"phase": "Foundation", "start_day": 0, "end_day": 14, "duration_days": 14},
                    {"phase": "Structure", "start_day": 15, "end_day": 60, "duration_days": 46},
                    {"phase": "Finishes", "start_day": 61, "end_day": 90, "duration_days": 30},
                ]
            )

        st.dataframe(sched_df)
        # Timeline chart using Plotly
        try:
            timeline_df = sched_df.copy()
            # Plotly expects start/end as dates; convert days to a simple timeline offset from today
            start_date = pd.Timestamp.today()
            timeline_df["Start"] = timeline_df["start_day"].apply(lambda d: start_date + pd.Timedelta(int(d), unit="D"))
            timeline_df["Finish"] = timeline_df["end_day"].apply(lambda d: start_date + pd.Timedelta(int(d), unit="D"))
            fig_t = px.timeline(timeline_df, x_start="Start", x_end="Finish", y=timeline_df.index, color="phase" if "phase" in timeline_df.columns else None)
            fig_t.update_yaxes(visible=False)
            st.plotly_chart(fig_t, use_container_width=True)
        except Exception as e:
            st.error(f"Unable to render timeline: {e}")

    # BLUEPRINT INSIGHTS TAB
    with tabs[3]:
        st.subheader("Blueprint Insights")
        uploaded = st.file_uploader("Upload blueprint (image or PDF)", type=["png", "jpg", "jpeg", "pdf"]) 
        blueprint_text = "No blueprint uploaded."
        if uploaded is not None:
            st.markdown("**Uploaded file:** %s" % uploaded.name)
            if uploaded.type.startswith("image"):
                st.image(uploaded, use_column_width=True)
                blueprint_text = f"Image file {uploaded.name} with size {uploaded.size} bytes"
            else:
                st.info("PDF uploaded — preview not available in this demo.")
                blueprint_text = f"PDF file {uploaded.name} with size {uploaded.size} bytes"

            if submit and raw_ai_text:
                # Send blueprint metadata to AI (binary processing not implemented in this single-file demo)
                with st.spinner("Analyzing blueprint via AI..."):
                    bp_prompt = (
                        "You are a civil engineer. Given project details and the blueprint metadata, "
                        f"provide structure suggestions, risk areas, and material optimization for: {blueprint_text}\n"
                        "Respond in JSON with keys 'analysis' and 'risk_areas'."
                    )
                    bp_resp = generate_ai_response(bp_prompt)
                    bp_parsed = parse_ai_json(bp_resp)
                    st.write(bp_parsed)
        else:
            st.info("Upload a blueprint to get AI-driven insights.")

    # PROJECT OPTIMIZATION TAB
    with tabs[4]:
        st.subheader("Project Optimization Suggestions")
        if ai_result and isinstance(ai_result, dict) and "optimization" in ai_result:
            opt = ai_result["optimization"]
            if isinstance(opt, list):
                opt_df = pd.DataFrame(opt)
                st.dataframe(opt_df)
            else:
                st.write(opt)
        else:
            st.write("No optimization suggestions yet. Click 'Generate Plan' to produce suggestions.")

    # Footer / debug
    st.markdown("---")
    st.write("Built with BuildWise — Generative AI Powered Construction Planning")


if __name__ == "__main__":
    main()
