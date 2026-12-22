from google import genai
from google.genai import types


def generate_intelligence_brief(
    api_key: str, analytics_df, filtered_df, focus_entity: str = "Entire Network"
) -> str:
    if not api_key:
        return (
            "Enter your Gemini API Key in the AI Insights tab or .env file to"
            " generate an AI intelligence briefing."
        )

    client = genai.Client(api_key=api_key)

    top_nodes = (
        analytics_df.head(8).to_string(index=False)
        if not analytics_df.empty
        else "No entities extracted."
    )
    evidence_lines = "\n".join(
        f"- [{r['record_id']} | {r['date']} |"
        f" {r.get('source_location', r.get('location', 'Unknown'))}]:"
        f" {r['narrative']}"
        for _, r in filtered_df.drop_duplicates(subset=["record_id"]).iterrows()
    )

    prompt = f"""
    You are an intelligence analyst assistant for NEXUS. Analyze the following structured investigation records and network centrality metrics.
    Focus Scope: {focus_entity}

    NETWORK CENTRALITY METRICS:
    {top_nodes}

    VERIFIED EVIDENCE RECORDS:
    {evidence_lines}

    Provide a concise, objective investigative brief with:
    1. **Key Network Hubs & Brokers** (cite exact FIR record IDs).
    2. **Operational & Location Patterns** (highlight recurring sites or timeline progression).
    3. **Recommended Verification Leads** (note any aliases or unverified links that require human review).
    Do not invent facts outside the provided records.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(),
    )
    return response.text