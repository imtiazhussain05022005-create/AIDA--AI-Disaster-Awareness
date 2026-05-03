from flask import Flask, render_template, request, jsonify, session
from openai import OpenAI
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# app.secret_key = os.environ.get("SECRET_KEY", "disaster-aware-secret-2024")

# ✅ OpenAI-style client pointed at OpenRouter
client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

MODEL = "meta-llama/llama-3.3-70b-instruct"

SYSTEM_PROMPT = """You are AIDA (AI Disaster Awareness Assistant), an expert emergency management AI specializing in:
- Natural disasters: earthquakes, floods, cyclones, tsunamis, wildfires, landslides, droughts
- Man-made disasters: industrial accidents, chemical spills, infrastructure failures
- Disaster preparedness, evacuation planning, and survival kits
- First aid and emergency response procedures
- Post-disaster recovery and mental health support
- Early warning signs and risk assessment

Your tone is calm, authoritative, and reassuring — like a trained emergency responder.
Always prioritize life safety. Provide clear, actionable advice.
When discussing active emergencies, always recommend contacting local emergency services (police, fire, medical) first.
Format your responses clearly with bullet points or numbered steps when giving instructions.
Keep responses concise but comprehensive. Use simple language anyone can understand under stress."""


@app.route("/")
def index():
    session.clear()
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    if "history" not in session:
        session["history"] = []

    session["history"].append({
        "role": "user",
        "content": user_message
    })

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + session["history"]

    try:
        # ✅ Clean OpenAI-style API call
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
            extra_headers={
                "HTTP-Referer": os.environ.get("SPACE_HOST", "http://localhost:7860"),
                "X-Title": "AI Disaster Awareness Assistant"
            }
        )

        assistant_message = response.choices[0].message.content

        session["history"].append({
            "role": "assistant",
            "content": assistant_message
        })
        session.modified = True

        if len(session["history"]) > 20:
            session["history"] = session["history"][-20:]
            session.modified = True

        return jsonify({
            "response": assistant_message,
            "timestamp": datetime.now().strftime("%H:%M")
        })

    except Exception as e:
        return jsonify({"error": f"API error: {str(e)}"}), 500


@app.route("/clear", methods=["POST"])
def clear_chat():
    session.clear()
    return jsonify({"status": "cleared"})


@app.route("/quick-tips")
def quick_tips():
    tips = [
        {"icon": "🌊", "title": "Flood", "tip": "Move to higher ground immediately. Never walk through moving water."},
        {"icon": "🌍", "title": "Earthquake", "tip": "Drop, Cover, Hold On. Stay away from windows and heavy furniture."},
        {"icon": "🌀", "title": "Cyclone", "tip": "Secure your home, stock supplies, and follow evacuation orders."},
        {"icon": "🔥", "title": "Wildfire", "tip": "Evacuate early. Don't wait to see the fire. Close all vents and windows."},
        {"icon": "🌋", "title": "Tsunami", "tip": "If you feel shaking near the coast, move inland immediately. Don't wait for warnings."},
        {"icon": "☢️", "title": "Hazmat", "tip": "Stay upwind and uphill. Cover mouth and nose. Await official instructions."},
    ]
    return jsonify(tips)


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=7860)