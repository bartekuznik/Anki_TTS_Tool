from edge_tts import list_voices, Communicate
from pathlib import Path
import logging

logger = logging.getLogger("AnkiTTS")

class EdgeTTSModule():
    def __init__(self):
        #self.all_voices = []
        self.all_voices_with_country_and_gender = []   
        self.country_list = []
        self.gender_list = []

    async def get_all_voices(self):
        try:
            all_voices_dict = await list_voices()

            self.country_list = []
            self.gender_list = []
            self.all_voices_with_country_and_gender = []

            for voice in all_voices_dict:
                self.country_list.append(voice['FriendlyName'].split(" - ")[1].split("(")[0])
                self.gender_list.append(voice['Gender'])
                country = voice['FriendlyName'].split(" - ")[1].split("(")[0]
                gender = voice['Gender']
                voice_name = voice['ShortName']
                record = {"Country": country, "Gender": gender, "Voice": voice_name}
                self.all_voices_with_country_and_gender.append(record)

            self.country_list = list(set(self.country_list))
            self.gender_list = list(set(self.gender_list))
            logger.info("Succesful voices list fetching")
            return self.all_voices_with_country_and_gender, self.country_list, self.gender_list
        
        except Exception:
            logger.exception("Error while fetching voices list")
            return [], [], []
    
    async def edge_tts_comunnicate(self, text, voice, path, name):
        filename = str(path / name)
        communicate = Communicate(text, voice)
        await communicate.save(filename)

    def set_audio_directory(self, path):
        origin_path = Path(path)
        parent_directory = origin_path.parent
        new_path = parent_directory / "audio"
        new_path.mkdir(parents=True, exist_ok=True)
        return new_path