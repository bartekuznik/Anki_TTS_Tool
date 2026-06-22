import customtkinter as ctk
import asyncio
from tkinter import filedialog
from CTkMessagebox import CTkMessagebox
from pathlib import Path
import queue
from audio_generation_service import AudioGenerator
from CTkScrollableDropdown.ctk_scrollable_dropdown import *
from CTKFloatSpinbox.ctk_float_spinbox import *
import logging


logger = logging.getLogger("AnkiTTS")

class UIApp(ctk.CTk):
    def __init__(self, edgetts, csvreader):
        super().__init__()
        self.geometry("600x600")
        self.edgetts = edgetts
        self.csvreader = csvreader
        self.communication_queue = queue.Queue()
        self.audiogenerator = AudioGenerator(self.edgetts, self.csvreader, self.communication_queue)
        
        #data from users
        self.csv_file = None
        self.filepath = None
        self.choosen_voice = None
        self.choosen_voice_country = None
        self.choosen_voice_gender = None
        self.chosen_column_name = None
        self.start_progressBar = False
        self.choosen_audio_speed = 1

        self.min_audio_speed_multiplier = 0.25
        self.max_audio_speed_multiplier = 2

        logger.info("Fetching available voices from Edge TTS...")
        self.all_voices_with_country_and_gender, self.country_list, self.gender_list = asyncio.run(edgetts.get_all_voices())
        self.filtered_voices = None
        self.build_ui()
        self.check_queue_loop()


    def build_ui(self):

        #Layout Frames
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0) 

        left_frame = ctk.CTkFrame(self, fg_color="transparent")
        left_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)

        right_frame = ctk.CTkFrame(self, fg_color="transparent")
        right_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        # Left Panel
        self.btn_search_file = ctk.CTkButton(left_frame, text="Search file...", command=self.get_file)
        self.btn_search_file.pack(pady=10, fill="x")

        self.optionmenu_column = customtkinter.CTkOptionMenu(left_frame, width=240, anchor="center")
        self.optionmenu_column.set("Choose column")
        self.optionmenu_column.pack(fill="x", padx=10, pady=10)

        self.column_dropdown = CTkScrollableDropdown(self.optionmenu_column, command=self.get_column_name)

        self.spinbox = FloatSpinbox(left_frame, width=150, step_size=0.05, max_audio_speed_multiplier=self.max_audio_speed_multiplier, min_audio_speed_multiplier=self.min_audio_speed_multiplier, command=self.get_voice_speed)
        self.spinbox.set(1)
        self.spinbox.pack(padx=20, pady=20)

        self.btn_transalte_input_column = ctk.CTkButton(left_frame, text="Generate audio", command=self.column_text_to_speech, state="disabled")
        self.btn_transalte_input_column.pack(pady=10, fill="x")

        # Right Panel
        self.optionmenu_country = customtkinter.CTkOptionMenu(right_frame, width=240, anchor="center")
        self.optionmenu_country.set("Choose country")
        self.optionmenu_country.pack(fill="x", padx=10, pady=10)

        CTkScrollableDropdown(self.optionmenu_country, values=sorted(self.country_list), command=self.get_country)

        self.optionmenu_gender = customtkinter.CTkOptionMenu(right_frame, width=240, anchor="center")
        self.optionmenu_gender.set("Choose gender")
        self.optionmenu_gender.pack(fill="x", padx=10, pady=10)

        CTkScrollableDropdown(self.optionmenu_gender, values=sorted(self.gender_list), command=self.get_gender)

        self.optionmenu = customtkinter.CTkOptionMenu(right_frame, width=240, anchor="center")
        self.optionmenu.set("Choose voice")
        self.optionmenu.pack(fill="x", padx=10, pady=10)

        self.initial_voices_list = sorted([voice_dict['Voice'] for voice_dict in self.all_voices_with_country_and_gender])
        self.optionmenu_dropdown = CTkScrollableDropdown(self.optionmenu, values=self.initial_voices_list, command=self.get_voice)

        logger.debug("Succesful UI components creation")


    def get_file(self):
        filepath = filedialog.askopenfilename(title="Choose CSV file...",filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        
        if filepath:
            self.filepath = filepath
            self.csv_name = Path(self.filepath).stem
            logger.info(f"User selected file: {self.filepath}")

        try:
            self.csvreader.columns, self.csvreader.df = self.csvreader.read_csv_file(self.filepath)
            if self.csvreader.columns:
                logger.info(f"Successfully loaded CSV. Detected columns: {self.csvreader.columns}")
                self.column_dropdown.configure(values=self.csvreader.columns)
                self.optionmenu_column.set("Choose column")
                self.chosen_column_name = None

        except Exception as e:
            logger.error(f"Failed to parse the selected CSV file: {e}")
            CTkMessagebox(title="Value Error", message="You must first choose file", icon="cancel")
            
    # def print_data(self):
    #     print(self.csvreader.df)

    def get_voice(self, choosen_voice):
        self.optionmenu.set(choosen_voice)
        self.choosen_voice = choosen_voice
        self.validate_inputs()
        logger.info(f"User selected voice: {self.choosen_voice}")

    def get_country(self, choosen_country):
        self.optionmenu_country.set(choosen_country)
        self.choosen_voice_country = choosen_country
        logger.debug(f"Country filter updated: {self.choosen_voice_country}")
        self.update_voice_dropdown(self.choosen_voice_country, self.choosen_voice_gender)

    def get_gender(self, choosen_gender):
        self.optionmenu_gender.set(choosen_gender)
        self.choosen_voice_gender = choosen_gender
        logger.debug(f"Gender filter updated: {self.choosen_voice_gender}")
        self.update_voice_dropdown(self.choosen_voice_country, self.choosen_voice_gender)

    def get_column_name(self, chosen_column):
        self.optionmenu_column.set(chosen_column)
        self.chosen_column_name = chosen_column
        self.validate_inputs()
        logger.info(f"Target dataset column selected: {self.chosen_column_name}")

    def get_voice_speed(self):
        self.choosen_audio_speed = self.spinbox.get()
        logger.info(f"User selected audio speed: {self.choosen_audio_speed}")
        
    def validate_inputs(self):
        if self.filepath and self.chosen_column_name and self.choosen_voice:
            self.btn_transalte_input_column.configure(state="normal")
            logger.debug("Validation passed: All forms filled. Unlock 'Generate' button.")
        else:
            self.btn_transalte_input_column.configure(state="disabled")

    def update_voice_dropdown(self, selected_country = None, selected_gender = None):
        self.filtered_voices = []

        for data in self.all_voices_with_country_and_gender:
            match_country = (selected_country is None or data['Country'] == selected_country)
            match_gender = (selected_gender is None or data['Gender'] == selected_gender)
        
            if match_country and match_gender:
                self.filtered_voices.append(data['Voice'])

        logger.debug(f"Filtered voice count: {len(self.filtered_voices)}")
        
        self.optionmenu_dropdown.configure(values=self.filtered_voices)
        self.optionmenu.set("Choose voice")
        self.choosen_voice = None

        self.validate_inputs()
        
    def check_queue_loop(self):
        try:
            while True:
                message = self.communication_queue.get_nowait()
                print(message)
                if message['type'] == "progress":
                    self.update_progresbar(message)
                elif message['type'] == "done":
                    logger.info("Audio generation workflow completed successfully.")
                    self.progressbar.grid_forget()
                    CTkMessagebox(title="Sukces", message="Generowanie dźwięku zakończone!", icon="check")
                    self.reset_ui_and_data()
                elif message['type'] == "log":
                    logger.debug(f"[Worker Thread Notification] {message.get('text')}")
        except queue.Empty:
            pass
        except Exception as e:
            logger.exception(f"Unexpected error caught inside the UI queue loop: {e}")
        finally:
            self.after(100, self.check_queue_loop)

    def update_progresbar(self, data):
        if self.start_progressBar:
            value = data['value']
            self.progressbar.set(value)

    def print_progressbar(self):
        logger.debug("Initializing a new progress bar view component.")
        self.progressbar = customtkinter.CTkProgressBar(self, width=300)
        self.progressbar.grid(row=1, column=0, columnspan=2, pady=20, sticky="")
        self.progressbar.set(0)

    def column_text_to_speech(self):
        try:
            if self.choosen_voice is None:
                raise ValueError("Lector voice cannot be empty.")

            logger.info("Starting background generation process...")
            logger.info(f"Parameters Summary -> File: {self.csv_name}, Target Column: {self.chosen_column_name}, Voice: {self.choosen_voice}")

            self.print_progressbar()
            self.start_progressBar = True
            self.audiogenerator.start_generation(self.chosen_column_name, self.filepath, self.csv_name, self.choosen_voice, self.choosen_audio_speed)

        except ValueError as val_err:
            logger.warning(f"Aborted generation run due to validation error: {val_err}")
            CTkMessagebox(title="Value Error", message="Choose voice first", icon="cancel")
        except Exception as process_err:
            logger.exception(f"Critical issue initialized during runtime setup: {process_err}")

    def reset_ui_and_data(self):
        self.filepath = None
        self.csv_name = None
        self.chosen_column_name = None
        self.start_progressbar = False 
        self.choosen_audio_speed = 1
        
        self.optionmenu_column.set("Choose column")
        self.column_dropdown.configure(values=[]) 
        
        self.btn_transalte_input_column.configure(state="disabled")
        logger.debug("UI and user data have been successfully reset")

   