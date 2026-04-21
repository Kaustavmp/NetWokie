import requests
import json
import subprocess

OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3"

def prompt_ollama_subprocess(prompt_text):
    """Fallback method using CLI as explicitly requested by user"""
    try:
        process = subprocess.Popen(
            ['ollama', 'run', OLLAMA_MODEL],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate(input=prompt_text)
        if process.returncode == 0:
            return stdout.strip()
        else:
            return f"Error: {stderr}"
    except Exception as e:
        return f"Failed to run ollama subprocess: {e}"

def analyze_network_traffic(network_summary_dict):
    """
    Sends network activity summaries to Ollama and receives AI analysis.
    The summary dictionary should contain devices, anomalies, and health score.
    """
    prompt = f"""
Analyze this network traffic summary and determine if it indicates suspicious activity.

Network Summary:
Total Devices: {network_summary_dict.get('total_devices', 0)}
Network Health Score: {network_summary_dict.get('health_score', 100)} / 100
Anomalies Detected: {network_summary_dict.get('anomalies', 0)}

Details:
{json.dumps(network_summary_dict.get('devices', []), indent=2)}

You must return your response in the following strict format:
Risk Level: [Low/Medium/High/Critical]
Explanation: [Your detailed explanation]
Recommended Action: [What should be done]
"""

    try:
        # We try the REST API first, if it fails we fall back to CLI.
        response = requests.post(OLLAMA_API_URL, json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return parse_ollama_response(result.get("response", ""))
        else:
            print(f"API Error ({response.status_code}). Falling back to subprocess.")
            raw_text = prompt_ollama_subprocess(prompt)
            return parse_ollama_response(raw_text)
            
    except requests.exceptions.RequestException:
        print("API connection failed. Ensure Ollama is running. Falling back to subprocess...")
        raw_text = prompt_ollama_subprocess(prompt)
        return parse_ollama_response(raw_text)

def parse_ollama_response(response_text):
    """
    Parses the raw text response into a structured dictionary.
    Expected format:
    Risk Level: ...
    Explanation: ...
    Recommended Action: ...
    """
    result = {
        "risk_level": "Unknown",
        "explanation": "Could not parse explanation.",
        "recommended_action": "No action recommended."
    }
    
    if not response_text or response_text.startswith("Failed to run") or response_text.startswith("Error:"):
        result["explanation"] = response_text
        return result
        
    lines = response_text.split('\n')
    current_key = None
    
    for line in lines:
        line_strip = line.strip()
        if line_strip.lower().startswith("risk level:"):
            result["risk_level"] = line_strip.split(":", 1)[1].strip()
            current_key = "risk_level"
        elif line_strip.lower().startswith("explanation:"):
            result["explanation"] = line_strip.split(":", 1)[1].strip()
            current_key = "explanation"
        elif line_strip.lower().startswith("recommended action:"):
            result["recommended_action"] = line_strip.split(":", 1)[1].strip()
            current_key = "recommended_action"
        elif current_key and line_strip:
            # Append multi-line content
            result[current_key] += " " + line_strip
            
    return result

if __name__ == "__main__":
    # Test functionality
    test_summary = {
        "total_devices": 3,
        "health_score": 80,
        "anomalies": 2,
        "devices": [
            {"ip": "192.168.1.5", "device_type": "Smartphone", "is_suspicious": False},
            {"ip": "192.168.1.12", "device_type": "Unknown", "is_suspicious": True}
        ]
    }
    
    print("Testing Ollama API connection...")
    resp = analyze_network_traffic(test_summary)
    print("\nParsed Response:")
    print(json.dumps(resp, indent=2))
