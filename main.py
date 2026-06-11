from csv_reader import CSVReader
from tts_service import EdgeTTSModule
from ui_app import UIApp
import logging
from pathlib import Path

logs_dir = Path("logs")
logs_dir.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("AnkiTTS")
logger.setLevel(logging.DEBUG)

log_info = logging.Formatter('%(asctime)s %(levelname)s: %(message)s')

file_handler = logging.FileHandler("logs/AnkiTTS_logs.log" , encoding="utf-8")
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(log_info)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.DEBUG) 
console_handler.setFormatter(log_info)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

if __name__ == "__main__":
    logger.info("Aplication start")
    edgetts = EdgeTTSModule()
    csvreader = CSVReader()
    uiapp = UIApp(edgetts, csvreader)
    uiapp.mainloop()
