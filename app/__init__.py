from flask import Flask
import os
import json
import random

app = Flask(__name__)

# CONFIGURE THIS: Point to your notes root directory
NOTES_ROOT = os.path.expanduser("~/files/")
CONFIG_FILE = "config.json"

# Ensure notes root exists
os.makedirs(NOTES_ROOT, exist_ok=True)


def load_config():
    """Load saved folder list from config, ensuring backward compatibility."""
    if not os.path.exists(CONFIG_FILE):
        return {"folders": []}
    
    with open(CONFIG_FILE, "r") as f:
        try:
            config = json.load(f)
        except json.JSONDecodeError:
            return {"folders": []} # Return default for corrupted file

    # Backward compatibility check
    if "folders" in config and config["folders"] and isinstance(config["folders"][0], str):
        # Old format detected, convert it
        new_folders = []
        for path in config["folders"]:
            # Simple conversion: use the last part of the path as the name
            display_name = os.path.basename(path.strip('/')) or os.path.basename(os.path.expanduser('~'))
            new_folders.append({
                "path": path,
                "displayName": display_name,
                "color": "#" + ''.join(random.choices('0123456789ABCDEF', k=6))
            })
        config["folders"] = new_folders
        # Save the converted config back
        save_config(config)

    return config


def save_config(config):
    """Save folder list to config"""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


from app import routes
