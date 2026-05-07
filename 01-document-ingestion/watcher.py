import time, os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from extractor import process_document
import json

WATCH_FOLDER = "uploads"

def wait_for_file_ready(path, timeout=10, interval=0.5):
    """Wait until file size stops changing — means writing is complete."""
    previous = -1
    elapsed = 0
    while elapsed < timeout:
        try:
            current = os.path.getsize(path)
        except FileNotFoundError:
            return False
        if current == previous and current > 0:
            return True
        previous = current
        time.sleep(interval)
        elapsed += interval
    return False

class PDFHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith(".pdf"):
            print(f"  Ignored (not a PDF): {event.src_path}")
            return
        print(f"\n  New PDF detected: {event.src_path}")
        ready = wait_for_file_ready(event.src_path)
        if not ready:
            print(f"  Skipped — file did not stabilise in time: {event.src_path}")
            return
        result = process_document(event.src_path)
        print(f"  Result: {json.dumps(result, indent=2)}")

def start_watcher():
    os.makedirs(WATCH_FOLDER, exist_ok=True)
    print(f"Watching folder: {WATCH_FOLDER}/")
    print("Drop a PDF in to test. Press Ctrl+C to stop.\n")

    handler = PDFHandler()
    observer = Observer()
    observer.schedule(handler, WATCH_FOLDER, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\nWatcher stopped.")
    observer.join()

if __name__ == "__main__":
    start_watcher()
