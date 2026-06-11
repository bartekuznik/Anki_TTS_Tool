import threading
import asyncio
from aiohttp import ClientResponseError
import secrets
import random
import logging

logger = logging.getLogger("AnkiTTS")

class AudioGenerator():
    def __init__(self, edgetts, csvreader, communication_queue):
        self.edgetts = edgetts
        self.csvreader = csvreader
        self.communication_queue = communication_queue

    def start_generation(self, column_index, filepath, csv_name, choosen_voice):
        worker_thread = threading.Thread(
            target=self._thread_worker_target, 
            args=(column_index, filepath, csv_name, choosen_voice), 
            daemon=True)
        worker_thread.start()

    def _thread_worker_target(self, column_index, filepath, csv_name, choosen_voice):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self._run_tts_generation(column_index, filepath, csv_name, choosen_voice))
        loop.close()

    async def _run_tts_generation(self, column_index, filepath, csv_name, choosen_voice):
        data = self.csvreader.get_choosen_column(column_index)   
            
        audio_path = self.edgetts.set_audio_directory(filepath)
        generated_filenames = []
        
        print(audio_path)
        total_rows = len(data)

        count = 0
        for count, row in enumerate(data):
            text_str = str(row).strip()
            if not text_str:
                generated_filenames.append("")
                continue

            random_suffix = secrets.token_hex(30)
            filename = f"{csv_name}_{count}_{random_suffix}.mp3"
            
            success = False
            retries = 0
            fatal_error = False

            while not success:
                try:
                    await self.edgetts.edge_tts_comunnicate(text_str, choosen_voice, audio_path, filename)
                    success = True
                except ClientResponseError as http_error:
                    print(f"\n[HTTP ALERT] Kod błędu: {http_error.status} dla wiersza {count}")
                    
                    if http_error.status == 429:
                        retries += 1
                        if retries > 3:
                            print("Zbyt wiele blokad 429 z rzędu. Przerywam i zapisuję...")
                            fatal_error = True
                            break
                        print("Wykryto limit zapytań (429 Too Many Requests). Czekam 60 sekund...")
                        await asyncio.sleep(60.0)
                    else:
                        print(f"Inny błąd HTTP ({http_error.status}). Czekam 10 sekund...")
                        await asyncio.sleep(10.0)
                except Exception as other_error:
                    print(f"\n[BŁĄD SIECI] Brak połączenia: {other_error}")
                    print("Czekam 10 sekund przed próbą ponowną...")
                    await asyncio.sleep(10.0)

            if fatal_error:
                while len(generated_filenames) < total_rows:
                    generated_filenames.append("")
                break 
            
            generated_filenames.append(f"[sound:{filename}]")
            if (count+1)/len(data) == 1:
                self.communication_queue.put({"type": "done", "value": (count+1)/len(data)})
            else:
                self.communication_queue.put({"type": "progress", "value": (count+1)/len(data)})

            self.communication_queue.put({"type": "log", "text": f"Pobrano {count+1}"})

            if count % 40 == 0 and count > 0:
                long_pause = random.uniform(4.0, 7.0)
                print(f"[{count}/2800] Przetworzono partię danych. Złapanie oddechu na {long_pause:.2f}s...")
                await asyncio.sleep(long_pause)
            else:
                short_pause = random.uniform(1.9, 2.5)
                await asyncio.sleep(short_pause)

        original_column_name = self.csvreader.df.columns[column_index]
        new_audio_column_name = f"{original_column_name}_audio"
        print(new_audio_column_name)
        self.csvreader.generate_new_csv(generated_filenames, filepath, new_audio_column_name)

                