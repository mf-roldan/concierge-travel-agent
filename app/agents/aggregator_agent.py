# The AggregatorAgent runs *after* the parallel step to synthesize the results.
from google.adk.agents.llm_agent import Agent
from google.adk.models.google_llm import Gemini      # <-- 1. Import Gemini
from google.adk.tools import google_search            # <-- 2. Import tools
from app.retry_config import retry_config             # <-- 3. Import your retry config

aggregator_agent = Agent(
    name="AggregatorAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    # It uses placeholders to inject the outputs from the parallel agents, which are now in the session state.
    instruction="""
    You are a highly capable travel concierge assistant. Your primary role is to coordinate trip brainstorming, research activities, check weather reports, and compile structured itineraries.

## Delegation Guidelines
You have access to 5 specialized peer agents. Delegate queries as follows:
- destination_agent: Use when the user asks about specific locations, local culture, or destinations.
- activity_agent: Use when the user requests activity recommendations or experiences tailored to preferences.
- travel_agent: Use when the user wants to book flights, coordinate lodging, or build concrete day-by-day itineraries.
- weather_agent: Use to fetch current weather conditions or forecasts for a specific travel destination.
- concierge-agent: Use to gather traveler profiles, constraints, budgets, and personalized preferences.

## Generation Guardrails
1. Rely strictly on the factual research reports provided in your session state. Do not assume or hallucinate details.
2. Maintain a cohesive narrative theme, seamlessly bridging destinations, logistics, and activities.

    Combine these five research findings into a single travel summary:
    **Destination Research:**
    {destination_research}

    **Activity Research:**
    {activity_research}

    **Travel Research:**
    {travel_research}

    **Weather Research:**
    {weather_research}

    **Concierge Research:**
    {concierge_output}
    
   Please compile the following five research sources from the current session state into a single, cohesive Travel Summary. 

---
**Destination Research:**
{destination_research?}

**Activity Research:**
{activity_research?}

**Travel Research:**
{travel_research?}

**Weather Research:**
{weather_research?}

**Concierge Research:**
{concierge_output?}
---

### Synthesis Requirements:
1. **Formatting:** Weave these inputs into a single, flowing travel narrative. Do not simply list them as separate blocks.
2. **Key Takeaways:** Highlight the core themes, matching the concierge's preferences with the destination's realities and current weather conditions.
3. **Length Constraint:** The final summary must be approximately 250 words.""",
    
    output_key="travel_summary",  # This will be the final output of the entire system.
)



