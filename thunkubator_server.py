#!/usr/bin/env python3
"""
Thunkubator Server - HTTP API Bridge
Connects the Ginnungagap UI to Thunkubator multi-agent framework

Usage:
    python thunkubator_server.py
    
Then point your UI to http://localhost:5000

Endpoints:
    GET  /api/agents           - List available agents
    POST /api/chat            - Single agent response
    POST /api/session          - Full multi-agent session
    GET  /api/scratchpads      - Get all scratchpad memories
    POST /api/scratchpad       - Update a scratchpad
    GET  /api/electric-sheep   - Get Electric Sheep document
    GET  /api/status           - Server status
"""

import subprocess
import json
import os
import sys
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# Path to Thunkubator script
THUNKUBATOR_SCRIPT = os.path.join(os.path.dirname(__file__), "Thunkubator_thunktank.py")

# Default models for each agent
DEFAULT_MODELS = {
    "explorer": "llama3",
    "skeptic": "phi4-mini", 
    "perturber": "qwen2.5:1.5b",
    "bridge": "mistral",
    "synthesizer": "mistral",
    "gardener": "llama3",
}

# Agent descriptions
AGENT_DESCRIPTIONS = {
    "explorer": "Generate possibilities. Push outward. Follow unlikely paths.",
    "skeptic": "Challenge assumptions. Expose weaknesses. Stress-test ideas.",
    "perturber": "Prevent premature convergence. Inject productive noise.",
    "bridge": "Translate. Connect agents. Connect ideas. Ask the unasked question.",
    "synthesizer": "Integrate competing viewpoints. Discover higher-order structure.",
    "gardener": "Cultivate the ecosystem across time. Tend the Electric Sheep."
}


# ============================================================
# API ENDPOINTS
# ============================================================

@app.route('/api/status', methods=['GET'])
def status():
    """Server health check"""
    return jsonify({
        'status': 'running',
        'thunkubator_script': THUNKUBATOR_SCRIPT,
        'exists': os.path.exists(THUNKUBATOR_SCRIPT),
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/agents', methods=['GET'])
def get_agents():
    """List all available agents"""
    agents = {}
    for agent_id, description in AGENT_DESCRIPTIONS.items():
        agents[agent_id] = {
            'name': agent_id.title(),
            'description': description,
            'default_model': DEFAULT_MODELS.get(agent_id, 'llama3'),
            'icon': get_agent_icon(agent_id)
        }
    return jsonify({'agents': agents})


@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Get a response from a single agent
    
    Request body:
    {
        "prompt": "your question or seed",
        "agent": "explorer",  // optional, defaults to explorer
        "model": "llama3",    // optional, overrides default
        "system": "custom system prompt"  // optional
    }
    """
    data = request.get_json()
    prompt = data.get('prompt', '')
    agent = data.get('agent', 'explorer')
    model = data.get('model', DEFAULT_MODELS.get(agent, 'llama3'))
    custom_system = data.get('system', None)
    
    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400
    
    # Build command
    cmd = [
        sys.executable, THUNKUBATOR_SCRIPT,
        prompt,
        '--agent', agent,
        '--model', model,
        '--json'
    ]
    
    # Add custom system prompt if provided
    if custom_system:
        cmd.extend(['--system', custom_system])
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120
        )
        
        if result.returncode != 0:
            return jsonify({
                'error': result.stderr or 'Thunkubator error',
                'stdout': result.stdout
            }), 500
        
        # Parse JSON output
        try:
            response_data = json.loads(result.stdout)
            return jsonify({
                'response': response_data.get('response', result.stdout),
                'agent': agent,
                'model': model,
                'status': 'success'
            })
        except json.JSONDecodeError:
            # Return raw output if not JSON
            return jsonify({
                'response': result.stdout,
                'agent': agent,
                'model': model,
                'status': 'success'
            })
    
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timeout - model took too long'}), 504
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/session', methods=['POST'])
def session():
    """
    Run a full multi-agent Thunkubator session
    
    Request body:
    {
        "prompt": "your seed topic",
        "rounds": 3,           // optional, defaults to 1
        "agents": ["explorer", "skeptic", "bridge"]  // optional
    }
    """
    data = request.get_json()
    prompt = data.get('prompt', '')
    rounds = data.get('rounds', 1)
    agents = data.get('agents', None)
    
    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400
    
    # Build command
    cmd = [
        sys.executable, THUNKUBATOR_SCRIPT,
        prompt,
        '--rounds', str(rounds),
        '--json'
    ]
    
    # Add specific agents if provided
    if agents:
        cmd.extend(['--agents'] + agents)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes for full session
        )
        
        if result.returncode != 0:
            return jsonify({
                'error': result.stderr or 'Thunkubator error',
                'stdout': result.stdout
            }), 500
        
        # Parse JSON output
        try:
            session_data = json.loads(result.stdout)
            return jsonify({
                'session': session_data,
                'prompt': prompt,
                'rounds': rounds,
                'agents': agents or list(AGENT_DESCRIPTIONS.keys()),
                'status': 'success'
            })
        except json.JSONDecodeError:
            return jsonify({
                'session': result.stdout,
                'prompt': prompt,
                'rounds': rounds,
                'status': 'success'
            })
    
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timeout - session took too long'}), 504
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scratchpads', methods=['GET'])
def get_scratchpads():
    """Get all agent scratchpad memories"""
    scratchpad_dir = os.path.join(os.path.dirname(__file__), "scratchpads")
    
    scratchpads = {}
    if os.path.exists(scratchpad_dir):
        for filename in os.listdir(scratchpad_dir):
            if filename.endswith('.txt'):
                role = filename[:-4]  # Remove .txt
                filepath = os.path.join(scratchpad_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        scratchpads[role] = f.read()
                except:
                    scratchpads[role] = "[Error reading file]"
    
    return jsonify({'scratchpads': scratchpads})


@app.route('/api/scratchpad/<role>', methods=['GET'])
def get_scratchpad(role):
    """Get a specific agent's scratchpad"""
    if role not in AGENT_DESCRIPTIONS:
        return jsonify({'error': 'Invalid agent role'}), 400
    
    scratchpad_dir = os.path.join(os.path.dirname(__file__), "scratchpads")
    filepath = os.path.join(scratchpad_dir, f"{role}.txt")
    
    if not os.path.exists(filepath):
        return jsonify({'role': role, 'content': ''})
    
    try:
        with open(filepath, 'r') as f:
            content = f.read()
        return jsonify({'role': role, 'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scratchpad/<role>', methods=['POST'])
def update_scratchpad(role):
    """Append to a specific agent's scratchpad"""
    if role not in AGENT_DESCRIPTIONS:
        return jsonify({'error': 'Invalid agent role'}), 400
    
    data = request.get_json()
    content = data.get('content', '')
    seed = data.get('seed', 'unknown')
    
    if not content:
        return jsonify({'error': 'Content is required'}), 400
    
    scratchpad_dir = os.path.join(os.path.dirname(__file__), "scratchpads")
    os.makedirs(scratchpad_dir, exist_ok=True)
    filepath = os.path.join(scratchpad_dir, f"{role}.txt")
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    try:
        with open(filepath, 'a') as f:
            f.write(f"\n[{timestamp} | seed: {seed}]\n{content}\n")
        return jsonify({'status': 'success', 'role': role})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/electric-sheep', methods=['GET'])
def get_electric_sheep():
    """Get the Electric Sheep living document"""
    electric_sheep_path = os.path.join(os.path.dirname(__file__), "electric_sheep.md")
    
    if not os.path.exists(electric_sheep_path):
        return jsonify({'content': ''})
    
    try:
        with open(electric_sheep_path, 'r') as f:
            content = f.read()
        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/electric-sheep', methods=['POST'])
def update_electric_sheep():
    """Append to the Electric Sheep document"""
    data = request.get_json()
    content = data.get('content', '')
    
    if not content:
        return jsonify({'error': 'Content is required'}), 400
    
    electric_sheep_path = os.path.join(os.path.dirname(__file__), "electric_sheep.md")
    
    try:
        with open(electric_sheep_path, 'a') as f:
            f.write(f"\n\n---\n\n{content}\n")
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_agent_icon(agent_id):
    """Get emoji icon for agent"""
    icons = {
        'explorer': '🌍',
        'skeptic': '🔍',
        'perturber': '⚡',
        'bridge': '🌉',
        'synthesizer': '🎨',
        'gardener': '🌱'
    }
    return icons.get(agent_id, '🤖')


# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("THUNKUBATOR SERVER")
    print("=" * 60)
    print(f"Thunkubator script: {THUNKUBATOR_SCRIPT}")
    print(f"Script exists: {os.path.exists(THUNKUBATOR_SCRIPT)}")
    print("=" * 60)
    print("Starting server on http://0.0.0.0:5000")
    print("=" * 60)
    print("\nEndpoints:")
    print("  GET  /api/status           - Server status")
    print("  GET  /api/agents           - List agents")
    print("  POST /api/chat            - Single agent response")
    print("  POST /api/session          - Full multi-agent session")
    print("  GET  /api/scratchpads      - All scratchpads")
    print("  GET  /api/scratchpad/<r>   - Specific scratchpad")
    print("  POST /api/scratchpad/<r>   - Update scratchpad")
    print("  GET  /api/electric-sheep   - Electric Sheep document")
    print("  POST /api/electric-sheep   - Update Electric Sheep")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=False)
