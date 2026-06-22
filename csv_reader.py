import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger("AnkiTTS")

class CSVReader():
    def __init__(self):
        self.df = None
        self.column_to_tts = None
        self.columns = None

    def read_csv_file(self, filepath: str):
        logger.info(f"Attempting to read CSV file from path: {filepath}")
        try:
            self.df = pd.read_csv(filepath, sep=";")
            self.columns = self.df.columns.tolist()
            logger.debug("File successfully read")
            return self.columns, self.df
        except FileNotFoundError:
            logger.error("File not found")
            return [], pd.DataFrame()   
        except Exception as e:
            logger.exception("Error while opening file: {e}")
            return [], pd.DataFrame()
        
    
    def get_choosen_column(self, column_name):
        logger.info(f"Extracting target column data for: '{column_name}'")
        try:
            self.column_to_tts = self.df[column_name]
            return self.column_to_tts
        except KeyError:
            logger.error(f"Column '{column_name}' does not exist in the current DataFrame.")
            return []
        except Exception as e:
            logger.error("Error while choosing column to generate audio: {e}")
            return []
    
    def generate_new_csv(self, new_column, path, new_column_name):
        path_obj = Path(path)
        self.df[f'{new_column_name}'] = new_column
        logger.info(f"Preparing to export updated dataset to: {new_csv_path}")
        try:
            new_csv_path = path_obj.parent / f"{path_obj.stem}_with_audio.csv"
            self.df.to_csv(new_csv_path, sep=";", index=False, encoding="utf-8-sig")
            logger.info("File successful created")
        except PermissionError:
            logger.error(f"Permission denied! Ensure the file is not open in another program (like Excel)")
        except Exception:
            logger.exception("Error while creating new file")