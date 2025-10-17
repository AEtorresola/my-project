= Changelog

== Initial Setup & Refactor
- Started with a single-file Flask application (`app.py`).
- Refactored the project into a more scalable structure with separate `run.py`, `app` directory, and `templates`.
- Fixed initial file browsing issues by locking the browser to the `~/files/` directory.

== Note Management & Editing
- Replaced the "recent notes" feature with a comprehensive "all notes" list.
- Implemented a backend API to list, search, and retrieve all managed notes.
- Added the ability to open any existing note in the editor.
- Upgraded the note creation form to also handle updating existing notes.
- Added a confirmation prompt to prevent losing unsaved changes.

== UI & Customization
- Replaced the folder selection dropdown with a dynamic, button-based interface.
- Added a configuration page to allow setting a custom display name and color for each folder.
- Integrated the folder colors into the main page, with both the category buttons and the note list reflecting the chosen colors.
