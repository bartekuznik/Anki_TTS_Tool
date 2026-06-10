import pandas as pd
import asyncio
from csv_reader import CSVReader
from tts_service import EdgeTTSModule
from ui_app import UIApp


if __name__ == "__main__":
    edgetts = EdgeTTSModule()
    csvreader = CSVReader()
    uiapp = UIApp(edgetts, csvreader)
    uiapp.mainloop()
