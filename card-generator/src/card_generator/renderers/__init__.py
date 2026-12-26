"""Card templates. Each module offers `plan` (layout, may raise) and `render`."""
from . import event, plant, utility

TEMPLATES = {"plant": plant, "event": event, "utility": utility}
OUTPUT_FOLDERS = {"plant": "plants", "event": "events", "utility": "utilities"}
