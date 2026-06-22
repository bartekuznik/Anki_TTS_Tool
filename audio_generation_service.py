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

    def start_generation(self, chosen_column_name, filepath, csv_name, choosen_voice, choosen_audio_speed):
        logger.info(f"Starting background generation thread for file: '{csv_name}'...")
        worker_thread = threading.Thread(
            target=self._thread_worker_target, 
            args=(chosen_column_name, filepath, csv_name, choosen_voice, choosen_audio_speed), 
            daemon=True)
        worker_thread.start()

    def _thread_worker_target(self, chosen_column_name, filepath, csv_name, choosen_voice, choosen_audio_speed):
        logger.debug("New event loop initialized inside worker thread.")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self._run_tts_generation(chosen_column_name, filepath, csv_name, choosen_voice, choosen_audio_speed))
        loop.close()

    async def _run_tts_generation(self, chosen_column_name, filepath, csv_name, choosen_voice, choosen_audio_speed):
        logger.info(f"Initializing dataset extraction for column: '{chosen_column_name}'")
        data = self.csvreader.get_choosen_column(chosen_column_name)   
            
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
                    await self.edgetts.edge_tts_comunnicate(text_str, choosen_voice, audio_path, filename, choosen_audio_speed)
                    success = True
                    logger.debug(f"Successfully generated audio for file: {filename}")
                except ClientResponseError as http_error:
                    logger.warning(f"[HTTP ALERT] Error code: {http_error.status} for row {count}")
                    
                    if http_error.status == 429:
                        retries += 1
                        if retries > 3:
                            logger.critical(f"Too many 429 blocks in a row at row {count}. Aborting and saving...")
                            fatal_error = True
                            break
                        logger.info("Rate limit detected (429 Too Many Requests). Waiting 60 seconds...")
                        await asyncio.sleep(60.0)
                    else:
                        logger.error(f"Other HTTP error ({http_error.status}). Waiting 10 seconds before retrying...")
                        await asyncio.sleep(10.0)
                except Exception as other_error:
                    logger.exception(f"[NETWORK ERROR] Connection lost while processing row {count}")
                    logger.info("Waiting 10 seconds before retrying...")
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
                logger.info(f"[{count}/{total_rows}] Data batch processed. Taking break for {long_pause:.2f}s...")
                await asyncio.sleep(long_pause)
            else:
                short_pause = random.uniform(1.9, 2.5)
                await asyncio.sleep(short_pause)

        new_audio_column_name = f"{chosen_column_name}_audio"
        print(new_audio_column_name)
        self.csvreader.generate_new_csv(generated_filenames, filepath, new_audio_column_name)

                