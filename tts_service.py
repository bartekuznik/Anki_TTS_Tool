from edge_tts import list_voices, Communicate
from pathlib import Path

class EdgeTTSModule():
    def __init__(self):
        self.all_voices = []    

    async def get_all_voices(self):
        all_voices_dict = await list_voices()
        for voice in all_voices_dict:
            self.all_voices.append(voice['ShortName'])
        
        print(self.all_voices)
        return self.all_voices
    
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