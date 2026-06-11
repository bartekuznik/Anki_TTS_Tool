import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger("AnkiTTS")

class CSVReader():
    def __init__(self):
        self.df = None
        self.column_to_tts = None

    def read_csv_file(self, filepath: str):
        try:
            self.df = pd.read_csv(filepath, sep=";")
            logger.debug("File successful read")
            return self.df
        except Exception:
            logger.exception("Error while opening file")
            self.df = None
            return None
        
    
    def get_choosen_column(self, index):
        self.column_to_tts = self.df.iloc[:,index]
        return self.column_to_tts
    
    def generate_new_csv(self, new_column, path, new_column_name):
        path_obj = Path(path)
        self.df[f'{new_column_name}'] = new_column
        try:
            new_csv_path = path_obj.parent / f"{path_obj.stem}_with_audio.csv"
            self.df.to_csv(new_csv_path, sep=";", index=False, encoding="utf-8-sig")
            logger.info("File successful created")
        except Exception:
            logger.exception("Error while creating new file")