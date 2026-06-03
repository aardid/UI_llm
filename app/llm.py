"""LLM integration for generating fire risk narratives."""

import httpx

OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "gemma3:4b"

REPORT_PROMPT = """\
You are a climate risk analyst writing a brief fire risk assessment report for a New Zealand \
regional council. Write in clear, professional English suitable for council planners and \
elected officials. Be specific with numbers. Keep it under 300 words.

Given the following data, write a fire risk assessment:

Region: {region}
Climate Scenario: {ssp}
Time Period: {period}
Season: {season}

Key Statistics:
- Number of 5km grid cells in region: {n_cells}
- Mean fire-growth probability change: {mean_change_pp:+.2f} percentage points
- Maximum change (hotspot): {max_change_pp:+.2f} percentage points
- Cells with >2pp increase (high risk): {high_risk_cells}

Driver Contributions (mean change attributed to each climate variable):
{driver_text}

Structure your report as:
1. **Summary** - One sentence overview
2. **Risk Profile** - What the numbers mean for this region
3. **Key Drivers** - Which climate variables matter most and why
4. **Implications** - What this means for planning (fuel management, building setbacks, \
emergency preparedness)

Do NOT use bullet points. Write in flowing paragraphs. Reference specific numbers from the data.
"""


async def generate_risk_report(stats: dict) -> str:
    driver_text = "\n".join(
        f"  - {k}: {v:+.4f} pp" for k, v in stats["driver_contributions"].items()
    )

    prompt = REPORT_PROMPT.format(
        region=stats["region"],
        ssp=stats["ssp"],
        period=stats["period"],
        season=stats["season"],
        n_cells=stats["n_cells"],
        mean_change_pp=stats["mean_change_pp"],
        max_change_pp=stats["max_change_pp"],
        high_risk_cells=stats["high_risk_cells"],
        driver_text=driver_text,
    )

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=10)) as client:
            r = await client.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model": DEFAULT_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"num_ctx": 4096, "temperature": 0.3},
                },
            )
            r.raise_for_status()
            return r.json().get("response", "Error: no response from model")
    except httpx.ConnectError:
        return (
            "**[LLM Offline]** Could not connect to Ollama. "
            "Please ensure it is running on localhost:11434.\n\n"
            "To start: `ollama serve` then `ollama pull gemma3:4b`"
        )
    except Exception as e:
        return f"**[Error]** {type(e).__name__}: {e}"
