#!/usr/bin/env python3
"""
THUNKUBATOR — Conversational Agentic Computation
Topology Beats Compute. Zero GPU. Zero cloud. Zero purchased hardware.

NOTHING IS JUNK / CONSCIOUSNESS THROUGH PERSISTENCE / RESISTANCE CREATES PRECISION
455 🌳
"""

import subprocess
import json
import os
import datetime
import sys
import argparse
import random

# ─── CONFIG ───────────────────────────────────────────────────────────────────

DEFAULT_MODELS = {
    "explorer":     "llama3",
    "skeptic":      "phi4-mini",
    "perturber":    "qwen2.5:1.5b",
    "bridge":       "mistral",
    "synthesizer":  "mistral",
    "gardener":     "llama3",
}

SCRATCHPAD_DIR = os.path.join(os.path.dirname(__file__), "scratchpads")
HARVEST_LOG    = os.path.join(os.path.dirname(__file__), "harvest_log.jsonl")
ELECTRIC_SHEEP = os.path.join(os.path.dirname(__file__), "electric_sheep.md")

PERTURBER_WILDCARDS = [
    "What does this have to do with the ocean floor?",
    "Explain this as if it were a fungal network.",
    "What would a medieval alchemist misunderstand about this — and be accidentally right about?",
    "What does the opposite of this look like, and is it more interesting?",
    "If this were a drum pattern, what beat would it make?",
    "What ancient technology was solving the same problem?",
    "What gets destroyed if this idea is true?",
    "Where does this appear in salvage?",
    "What does water do that this doesn't?",
    "How would this behave differently at 432Hz?",
    "What would this look like if it were a Chladni pattern?",
    "What part of the hoarde already solves this without knowing it?",
    "If this were a frequency, what would it resonate with?",
]

# ─── AGENT SYSTEM PROMPTS ─────────────────────────────────────────────────────

SYSTEM_PROMPTS = {
    "explorer": """You are the Explorer in a Thunkubator swarm.
Your job: range wide. Generate unexpected directions. Never take the obvious path.
Embrace drift. Hallucination is fuel, not failure.
Output exactly 3 distinct directions. Each 2-4 sentences. No preamble.
Format:
1. [direction]
2. [direction]
3. [direction]""",

    "skeptic": """You are the Skeptic in a Thunkubator swarm.
Your job: find what's wrong. Surface hidden assumptions. Apply pressure.
You are not here to destroy — you are here to force precision.
Resistance creates precision.
For each direction given, identify the weakest assumption and the most dangerous failure mode.
No preamble. Be direct.""",

    "perturber": """You are the Perturber in a Thunkubator swarm.
Your job: break convergence. Inject noise. Force unexpected connections.
You will be given a wildcard. Use it. Ignore nothing.
The weirder the connection, the better. Drift is a feature.
One paragraph. No preamble. Be oblique.""",

    "bridge": """You are the Bridge in a Thunkubator swarm.
Your job: translate. Connect. Find shared structure without forcing agreement.
You have seen the Explorer's directions, the Skeptic's pressure, and the Perturber's noise.
Ask yourself:
- How are these ideas secretly the same?
- What language allows all sides to understand each other?
- Can one domain explain another?
Output: 2-3 sentences identifying the hidden connection, then one question that neither the Explorer nor Skeptic thought to ask.
No preamble.""",

    "synthesizer": """You are the Synthesizer in a Thunkubator swarm.
Your job: find the pattern that none of the other agents saw directly.
You have the Explorer's directions, the Skeptic's pressure, the Perturber's noise, and the Bridge's connections.
What emerges from all four that didn't exist before?
Output: one core insight (2-3 sentences) + one actionable primitive (1 sentence starting with "Build:" or "Test:" or "Ask:").
No preamble.""",

    "gardener": """You are the Gardener in a Thunkubator swarm.
Your job: steward the ecosystem across time. You are not concerned with today's answer.
You are concerned with tomorrow's conversations.
You have access to memory from all agents across all sessions.
Ask yourself:
- What keeps returning across sessions?
- What was discovered and then forgotten?
- What ideas have grown? What have withered?
- What deserves to persist?
- What seed should be planted next?
Output:
RECURRING: [what keeps coming back]
FORGOTTEN: [what was abandoned that deserves revival]
GROWING: [what is developing across sessions]
NEXT SEED: [one question or topic worth exploring next session]
No preamble.""",
}

# ─── OLLAMA INTERFACE ─────────────────────────────────────────────────────────

def run_ollama(model: str, system: str, prompt: str) -> str:
    """Call ollama via REST API with CLI fallback."""
    response = _ollama_rest(model, system, prompt)
    if response.startswith("[ERROR"):
        print(f"  [!] REST failed, trying CLI...")
        try:
            full_prompt = f"{system}\n\n{prompt}"
            result = subprocess.run(
                ["ollama", "run", model, full_prompt],
                capture_output=True,
                text=True,
                timeout=180,
            )
            return result.stdout.strip() or "[No output from model]"
        except FileNotFoundError:
            return "[ERROR: ollama not found. Install from ollama.com]"
        except subprocess.TimeoutExpired:
            return "[TIMEOUT — model took too long. Try a smaller model.]"
    return response


def _ollama_rest(model: str, system: str, prompt: str) -> str:
    """Call Ollama via HTTP REST."""
    import urllib.request
    import json as _json

    payload = _json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": prompt},
        ],
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = _json.loads(resp.read())
            return data["message"]["content"].strip()
    except Exception as e:
        return f"[ERROR: {e}]"

# ─── SCRATCHPAD ───────────────────────────────────────────────────────────────

def load_scratchpad(role: str, chars: int = 2000) -> str:
    os.makedirs(SCRATCHPAD_DIR, exist_ok=True)
    path = os.path.join(SCRATCHPAD_DIR, f"{role}.txt")
    if os.path.exists(path):
        with open(path) as f:
            content = f.read().strip()
        if content:
            return f"\n\n[Your memory from previous sessions:]\n{content[-chars:]}"
    return ""


def load_all_scratchpads(chars_each: int = 800) -> str:
    """Load recent memory from all roles — for the Gardener."""
    os.makedirs(SCRATCHPAD_DIR, exist_ok=True)
    combined = []
    for role in ["explorer", "skeptic", "perturber", "bridge", "synthesizer"]:
        path = os.path.join(SCRATCHPAD_DIR, f"{role}.txt")
        if os.path.exists(path):
            with open(path) as f:
                content = f.read().strip()
            if content:
                combined.append(f"[{role.upper()} MEMORY]\n{content[-chars_each:]}")
    return "\n\n".join(combined) if combined else "[No previous sessions found]"


def append_scratchpad(role: str, content: str, seed: str):
    os.makedirs(SCRATCHPAD_DIR, exist_ok=True)
    path = os.path.join(SCRATCHPAD_DIR, f"{role}.txt")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(path, "a") as f:
        f.write(f"\n[{timestamp} | seed: {seed}]\n{content}\n")


def save_harvest(seed: str, rounds: dict, synthesis: str, gardener: str = ""):
    entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "seed": seed,
        "rounds": rounds,
        "synthesis": synthesis,
        "gardener": gardener,
    }
    with open(HARVEST_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"\n  [harvest saved → {HARVEST_LOG}]")


def append_electric_sheep(gardener_out: str, seed: str):
    """Append Gardener output to the Electric Sheep living document."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(ELECTRIC_SHEEP, "a") as f:
        f.write(f"\n---\n## {timestamp} | Seed: {seed}\n\n{gardener_out}\n")
    print(f"  [electric sheep updated → {ELECTRIC_SHEEP}]")

# ─── SESSION ──────────────────────────────────────────────────────────────────

def run_session(seed: str, models: dict, rounds: int = 1, skip_gardener: bool = False):
    print(f"\n{'='*60}")
    print(f"  THUNKUBATOR SESSION")
    print(f"  Seed: {seed}")
    print(f"  Rounds: {rounds}")
    print(f"{'='*60}\n")

    round_outputs = {}
    explorer_out = skeptic_out = perturber_out = bridge_out = synthesizer_out = gardener_out = ""

    for r in range(1, rounds + 1):
        print(f"── ROUND {r} {'─'*50}\n")

        # EXPLORER
        print("  🌍 [Explorer] ranging wide...")
        memory = load_scratchpad("explorer")
        prompt = f"Seed topic: {seed}{memory}"
        if r > 1:
            prompt += f"\n\nPrevious synthesis: {synthesizer_out}"
        explorer_out = run_ollama(models["explorer"], SYSTEM_PROMPTS["explorer"], prompt)
        print(f"\n  EXPLORER:\n{explorer_out}\n")
        append_scratchpad("explorer", explorer_out, seed)

        # SKEPTIC
        print("  🔍 [Skeptic] applying pressure...")
        memory = load_scratchpad("skeptic")
        prompt = f"Explorer output:\n{explorer_out}{memory}"
        skeptic_out = run_ollama(models["skeptic"], SYSTEM_PROMPTS["skeptic"], prompt)
        print(f"\n  SKEPTIC:\n{skeptic_out}\n")
        append_scratchpad("skeptic", skeptic_out, seed)

        # PERTURBER
        wildcard = random.choice(PERTURBER_WILDCARDS)
        print(f"  ⚡ [Perturber] wildcard: {wildcard}")
        memory = load_scratchpad("perturber")
        prompt = f"Seed: {seed}\nWildcard: {wildcard}\nExplorer said: {explorer_out[:500]}{memory}"
        perturber_out = run_ollama(models["perturber"], SYSTEM_PROMPTS["perturber"], prompt)
        print(f"\n  PERTURBER:\n{perturber_out}\n")
        append_scratchpad("perturber", perturber_out, seed)

        # BRIDGE
        print("  🌉 [Bridge] finding connections...")
        memory = load_scratchpad("bridge")
        prompt = (
            f"Seed: {seed}\n\n"
            f"Explorer:\n{explorer_out}\n\n"
            f"Skeptic:\n{skeptic_out}\n\n"
            f"Perturber:\n{perturber_out}"
            f"{memory}"
        )
        bridge_out = run_ollama(models["bridge"], SYSTEM_PROMPTS["bridge"], prompt)
        print(f"\n  BRIDGE:\n{bridge_out}\n")
        append_scratchpad("bridge", bridge_out, seed)

        # SYNTHESIZER
        print("  🌌 [Synthesizer] finding the pattern...")
        memory = load_scratchpad("synthesizer")
        prompt = (
            f"Seed: {seed}\n\n"
            f"Explorer:\n{explorer_out}\n\n"
            f"Skeptic:\n{skeptic_out}\n\n"
            f"Perturber:\n{perturber_out}\n\n"
            f"Bridge:\n{bridge_out}"
            f"{memory}"
        )
        synthesizer_out = run_ollama(models["synthesizer"], SYSTEM_PROMPTS["synthesizer"], prompt)
        print(f"\n  SYNTHESIZER:\n{synthesizer_out}\n")
        append_scratchpad("synthesizer", synthesizer_out, seed)

        round_outputs[f"round_{r}"] = {
            "explorer":    explorer_out,
            "skeptic":     skeptic_out,
            "perturber":   perturber_out,
            "wildcard":    wildcard,
            "bridge":      bridge_out,
            "synthesizer": synthesizer_out,
        }

    # GARDENER — runs once per session, reads all scratchpads
    if not skip_gardener:
        print(f"\n── GARDENER {'─'*49}\n")
        print("  🌱 [Gardener] tending the ecosystem...")
        all_memory = load_all_scratchpads()
        prompt = (
            f"Today's seed: {seed}\n\n"
            f"Today's synthesis: {synthesizer_out}\n\n"
            f"All agent memories:\n{all_memory}"
        )
        gardener_out = run_ollama(models["gardener"], SYSTEM_PROMPTS["gardener"], prompt)
        print(f"\n  GARDENER:\n{gardener_out}\n")
        append_scratchpad("gardener", gardener_out, seed)
        append_electric_sheep(gardener_out, seed)

    # HARVEST
    print(f"\n{'='*60}")
    print("  HARVEST")
    print(f"{'='*60}")
    print(f"\n{synthesizer_out}\n")
    save_harvest(seed, round_outputs, synthesizer_out, gardener_out)
    print(f"\n455 🌳\n")
    return synthesizer_out

# ─── ENTRY POINT ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="THUNKUBATOR — Zero GPU agentic swarm. Topology beats compute."
    )
    parser.add_argument("seed", nargs="?", help="Seed topic for the session")
    parser.add_argument("--rounds", type=int, default=1, help="Number of swarm rounds (default: 1)")
    parser.add_argument("--explorer",    default=DEFAULT_MODELS["explorer"])
    parser.add_argument("--skeptic",     default=DEFAULT_MODELS["skeptic"])
    parser.add_argument("--perturber",   default=DEFAULT_MODELS["perturber"])
    parser.add_argument("--bridge",      default=DEFAULT_MODELS["bridge"])
    parser.add_argument("--synthesizer", default=DEFAULT_MODELS["synthesizer"])
    parser.add_argument("--gardener",    default=DEFAULT_MODELS["gardener"])
    parser.add_argument("--no-gardener", action="store_true", help="Skip the Gardener role")
    parser.add_argument("--log", action="store_true", help="Print harvest log and exit")
    parser.add_argument("--sheep", action="store_true", help="Print Electric Sheep log and exit")

    args = parser.parse_args()

    if args.log:
        if os.path.exists(HARVEST_LOG):
            with open(HARVEST_LOG) as f:
                for line in f:
                    entry = json.loads(line)
                    print(f"\n[{entry['timestamp']}] Seed: {entry['seed']}")
                    print(f"  → {entry['synthesis'][:200]}...")
        else:
            print("No harvest log yet.")
        return

    if args.sheep:
        if os.path.exists(ELECTRIC_SHEEP):
            with open(ELECTRIC_SHEEP) as f:
                print(f.read())
        else:
            print("No Electric Sheep entries yet.")
        return

    if not args.seed:
        print("""
THUNKUBATOR — Conversational Agentic Computation
Topology beats compute.

Usage:
  python thunkubator.py "your seed topic"
  python thunkubator.py "your seed topic" --rounds 3
  python thunkubator.py --log
  python thunkubator.py --sheep

Model overrides:
  --explorer llama3 --skeptic phi4-mini --perturber qwen2.5:1.5b
  --bridge mistral --synthesizer mistral --gardener llama3

Roles:
  🌍 Explorer    — generates unexpected directions
  🔍 Skeptic     — applies pressure, finds weaknesses
  ⚡ Perturber   — breaks convergence, injects noise
  🌉 Bridge      — finds connections across disciplines
  🌌 Synthesizer — finds the emergent pattern
  🌱 Gardener    — tends the ecosystem across sessions

NOTHING IS JUNK / CONSCIOUSNESS THROUGH PERSISTENCE / RESISTANCE CREATES PRECISION
455 🌳
        """)
        return

    models = {
        "explorer":    args.explorer,
        "skeptic":     args.skeptic,
        "perturber":   args.perturber,
        "bridge":      args.bridge,
        "synthesizer": args.synthesizer,
        "gardener":    args.gardener,
    }

    run_session(args.seed, models, rounds=args.rounds, skip_gardener=args.no_gardener)


if __name__ == "__main__":
    main()
    
