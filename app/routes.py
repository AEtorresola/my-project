from flask import jsonify, render_template, request
from app import app, load_config, save_config, NOTES_ROOT
import os
from datetime import datetime


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/config")
def config_page():
    return render_template("config.html")


@app.route("/folders", methods=["GET"])
def get_folders():
    """Get configured folders from config file"""
    config = load_config()
    return jsonify({"folders": config.get("folders", [])})


@app.route("/config/get", methods=["GET"])
def get_config():
    """Get current configuration"""
    config = load_config()
    return jsonify(config)


@app.route("/config/browse", methods=["GET"])
def browse_folders():
    """Browse directories sequentially, constrained to ~/files/."""
    base_dir = os.path.expanduser("~/files")
    # The 'path' query parameter is now a path relative to base_dir
    relative_path = request.args.get("path", "")
    
    # Securely join the base directory with the relative path
    full_path = os.path.abspath(os.path.join(base_dir, relative_path))

    # Security check: Ensure the resolved path is within the base directory
    if not full_path.startswith(base_dir):
        return jsonify({"error": "Invalid path"}), 400

    try:
        folders = []
        items = os.listdir(full_path)
        for item in sorted(items):
            item_path = os.path.join(full_path, item)
            if os.path.isdir(item_path):
                # Return the path relative to base_dir for the next request
                new_relative_path = os.path.relpath(item_path, base_dir)
                folders.append({"name": item, "path": new_relative_path})
        
        # Return the current relative path for breadcrumb rendering
        return jsonify({"folders": folders, "current_path": relative_path})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/config/save", methods=["POST"])
def save_config_route():
    """Save folder configuration"""
    try:
        data = request.get_json()
        config = {"folders": data.get("folders", [])}
        save_config(config)
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def parse_note_frontmatter(filepath):
    """Parses YAML frontmatter from a .typ file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            if not content.startswith("---"):
                return None

            end_frontmatter = content.find("---", 3)
            if end_frontmatter == -1:
                return None

            frontmatter_str = content[3:end_frontmatter]
            note_content = content[end_frontmatter + 3 :].lstrip()
            
            meta = {"tags": ""}
            for line in frontmatter_str.split("\n"):
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
            
            meta['content'] = note_content
            return meta
    except Exception:
        return None

@app.route("/api/notes", methods=["GET"])
def get_all_notes():
    """Get all .typ files with frontmatter from configured folders."""
    search_query = request.args.get("query", "").lower()
    search_tags = [tag.strip() for tag in request.args.get("tags", "").lower().split(",") if tag.strip()]
    
    notes = []
    config = load_config()
    folders = config.get("folders", [])

    if not folders:
        return jsonify({"notes": []})

    # Prepare folder paths for efficient lookup
    folder_map = {os.path.expanduser(f['path']): f for f in folders}

    for folder_path, folder_config in folder_map.items():
        if not os.path.exists(folder_path):
            continue

        for root, _, files in os.walk(folder_path):
            for file in files:
                if file.endswith(".typ"):
                    filepath = os.path.join(root, file)
                    meta = parse_note_frontmatter(filepath)
                    
                    if meta:
                        # Search logic
                        content_for_search = meta.get('content', '')
                        title_for_search = meta.get('title', '')
                        
                        matches_query = (search_query in content_for_search.lower() or
                                         search_query in title_for_search.lower())
                        
                        note_tags = {tag.strip() for tag in meta.get('tags', '').lower().split(',')}
                        matches_tags = all(stag in note_tags for stag in search_tags)

                        if matches_query and matches_tags:
                            notes.append({
                                "path": filepath,
                                "title": meta.get("title", "Untitled"),
                                "tags": meta.get("tags", ""),
                                "mtime": os.path.getmtime(filepath),
                                "color": folder_config.get("color", "#00ff88") # Add color here
                            })

    notes.sort(key=lambda x: x["mtime"], reverse=True)
    return jsonify({"notes": notes})

@app.route("/api/note", methods=["GET"])
def get_note():
    """Get a single note's content."""
    filepath = request.args.get("path", "")
    if not filepath or not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404
    
    # Security check: ensure file is within a configured folder
    config = load_config()
    allowed_folders = [os.path.expanduser(f['path']) for f in config.get("folders", [])]
    if not any(os.path.abspath(filepath).startswith(folder) for folder in allowed_folders):
        return jsonify({"error": "Access denied"}), 403

    meta = parse_note_frontmatter(filepath)
    if not meta:
        return jsonify({"error": "Invalid note format"}), 500
        
    return jsonify({
        "title": meta.get("title", "Untitled"),
        "tags": meta.get("tags", ""),
        "content": meta.get("content", "")
    })

@app.route("/api/note", methods=["POST", "PUT"])
def save_note():
    """Create or update a note."""
    try:
        data = request.get_json()
        title = data.get("title", "").strip()
        tags = data.get("tags", "").strip()
        content = data.get("content", "").strip()
        filepath = data.get("path", "").strip() # For updates

        if not title:
            return jsonify({"error": "Title is required"}), 400

        # If path is provided, it's an update (PUT)
        if request.method == 'PUT' and filepath:
            target_filepath = filepath
            if not os.path.exists(target_filepath):
                 return jsonify({"error": "File to update not found"}), 404
        # Otherwise, it's a new note (POST)
        else:
            folder = data.get("folder", "").strip()
            if not folder:
                return jsonify({"error": "Folder is required for new notes"}), 400
            
            sanitized_filename = "".join(c for c in title.lower().replace(" ", "-") if c.isalnum() or c in "-_") + ".typ"
            target_dir = os.path.expanduser(folder)
            target_filepath = os.path.join(target_dir, sanitized_filename)

            if os.path.exists(target_filepath):
                timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                target_filepath = target_filepath.replace(".typ", f"-{timestamp}.typ")

        # Build file content
        file_content = f"---\n"
        file_content += f"title: {title}\n"
        file_content += f"date: {datetime.now().strftime('%Y-%m-%d')}\n"
        if tags:
            file_content += f"tags: {tags}\n"
        file_content += f"---\n\n{content}"

        with open(target_filepath, "w", encoding="utf-8") as f:
            f.write(file_content)

        return jsonify({"status": "success", "path": target_filepath})

    except Exception as e:
        return jsonify({"error": str(e)}), 500
