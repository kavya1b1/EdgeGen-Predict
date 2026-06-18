import os
import json
from groq import Groq

# Renamed file kept as gemini.py for import compatibility
# but now uses Groq API under the hood

_client = None

def get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key:
            return None
        _client = Groq(api_key=api_key)
    return _client


def generate_maintenance_report(machine_data: dict, sensor_data: dict, anomalies: list, prediction: dict) -> dict:
    """Use Groq (LLaMA-3) to generate AI-powered maintenance insights."""

    prompt = f"""You are an industrial maintenance AI expert. Analyze the following machine data and provide a structured maintenance report.

Machine: {machine_data.get('name')} ({machine_data.get('type')})
Location: {machine_data.get('location')}
Current Health Score: {machine_data.get('health_score')}%
Status: {machine_data.get('status')}

Latest Sensor Readings:
- Temperature: {sensor_data.get('temperature', 'N/A')} °C
- Pressure: {sensor_data.get('pressure', 'N/A')} PSI
- RPM: {sensor_data.get('rpm', 'N/A')}
- Vibration: {sensor_data.get('vibration', 'N/A')} mm/s
- Power Consumption: {sensor_data.get('power_consumption', 'N/A')} kW

Detected Anomalies:
{_format_anomalies(anomalies)}

Failure Prediction:
- Failure Probability: {prediction.get('failure_probability', 0) * 100:.1f}%
- Estimated Failure Window: {prediction.get('estimated_failure_hours', 'N/A')} hours
- Predicted Failure Type: {prediction.get('failure_type', 'Unknown')}

Respond ONLY with a valid JSON object — no markdown, no explanation, no code fences.
Use exactly these keys:
{{
  "risk_summary": "2-3 sentence overall risk assessment",
  "root_cause": "Technical root cause analysis in 2-3 sentences",
  "recommendations": "3-5 specific actionable maintenance steps as a numbered list",
  "priority": "immediate|high|medium|low",
  "estimated_downtime": "estimated maintenance window in hours"
}}"""

    client = get_client()
    if client is None:
        return _fallback_report(machine_data, anomalies, prediction)

    try:
        response = client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[
                {
                    "role": "system",
                    "content": "You are an industrial maintenance AI expert. Always respond with valid JSON only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            max_tokens=1024,
        )

        text = response.choices[0].message.content.strip()

        # Strip markdown fences if model adds them anyway
        if "```" in text:
            parts = text.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                try:
                    return json.loads(part)
                except Exception:
                    continue

        return json.loads(text)

    except Exception as e:
        print(f"[Groq] Error: {e}")
        return _fallback_report(machine_data, anomalies, prediction)


def _format_anomalies(anomalies: list) -> str:
    if not anomalies:
        return "None detected"
    return "\n".join([f"- [{a['severity'].upper()}] {a['message']}" for a in anomalies])


def _fallback_report(machine_data: dict, anomalies: list, prediction: dict) -> dict:
    health = machine_data.get("health_score", 100)
    prob = prediction.get("failure_probability", 0) * 100
    status = machine_data.get("status", "healthy")

    if status == "critical" or prob > 70:
        priority = "immediate"
        risk = f"{machine_data.get('name')} is in critical condition with {prob:.0f}% failure probability. Immediate shutdown and inspection required to prevent catastrophic failure."
        cause = "Multiple sensor readings exceed critical thresholds, indicating severe mechanical stress. Likely bearing failure or seal degradation in progress."
        recs = "1. Shut down machine immediately\n2. Inspect bearings and seals\n3. Check lubrication system\n4. Replace worn components\n5. Run diagnostics before restart"
    elif status == "warning" or prob > 30:
        priority = "high"
        risk = f"{machine_data.get('name')} shows warning signs with {prob:.0f}% failure probability. Schedule maintenance within 24-48 hours."
        cause = "Sensor anomalies suggest early-stage wear. Elevated readings indicate developing issues that need prompt attention."
        recs = "1. Schedule maintenance within 48 hours\n2. Inspect lubrication levels\n3. Check alignment and balance\n4. Monitor closely until serviced\n5. Prepare replacement parts"
    else:
        priority = "medium"
        risk = f"{machine_data.get('name')} is operating normally with health score {health:.0f}%. Continue standard monitoring schedule."
        cause = "No significant anomalies detected. Machine operating within normal parameters."
        recs = "1. Continue routine monitoring\n2. Perform scheduled lubrication\n3. Log readings for trend analysis\n4. Schedule next inspection per standard interval\n5. No immediate action required"

    return {
        "risk_summary": risk,
        "root_cause": cause,
        "recommendations": recs,
        "priority": priority,
        "estimated_downtime": "2-4" if priority == "immediate" else "1-2" if priority == "high" else "0.5-1"
    }
