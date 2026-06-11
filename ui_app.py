import customtkinter as ctk
import asyncio
from tkinter import filedialog
from CTkMessagebox import CTkMessagebox
from pathlib import Path
import queue
from audio_generation_service import AudioGenerator
from CTkScrollableDropdown.ctk_scrollable_dropdown import *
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
        self.column_index = None
        self.start_progressBar = False

        self.all_voices_with_country_and_gender, self.country_list, self.gender_list = asyncio.run(edgetts.get_all_voices())
        self.filtered_voices = None
        self.build_ui()
        self.check_queue_loop()


    def build_ui(self):

        left_frame = ctk.CTkFrame(self, fg_color="transparent")
        left_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        right_frame = ctk.CTkFrame(self, fg_color="transparent")
        right_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        
        self.btn_search_file = ctk.CTkButton(left_frame, text="Search file...", command=self.get_file)
        self.btn_search_file.pack(pady=10, fill="x")

        self.btn_print_dataframe = ctk.CTkButton(left_frame, text="Print", command=self.print_data)
        self.btn_print_dataframe.pack(pady=10, fill="x")

        self.input_column_index = ctk.CTkEntry(left_frame, placeholder_text="Enter column index...")
        self.input_column_index.pack(pady=10, fill="x")

        self.btn_get_input_column_index = ctk.CTkButton(left_frame, text="Save column index", command=self.get_column_index, state="disabled")
        self.btn_get_input_column_index.pack(pady=10, fill="x")

        self.btn_transalte_input_column = ctk.CTkButton(left_frame, text="Generate audio", command=self.column_text_to_speech, state="disabled")
        self.btn_transalte_input_column.pack(pady=10, fill="x")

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
            print(f"Chosen file: {self.filepath}")

        try:
            self.csvreader.df = self.csvreader.read_csv_file(self.filepath)
            self.btn_get_input_column_index.configure(state="normal")
        except ValueError:
            CTkMessagebox(title="Value Error", message="You must first choose file", icon="cancel")
            
    def print_data(self):
        print(self.csvreader.df)

    def get_voice(self, choosen_voice):
        self.optionmenu.set(choosen_voice)
        self.choosen_voice = choosen_voice
        print(self.choosen_voice)

    def get_country(self, choosen_country):
        self.optionmenu_country.set(choosen_country)
        self.choosen_voice_country = choosen_country
        self.update_voice_dropdown(self.choosen_voice_country, self.choosen_voice_gender)
        print(self.choosen_voice_country)

    def get_gender(self, choosen_gender):
        self.optionmenu_gender.set(choosen_gender)
        self.choosen_voice_gender = choosen_gender
        self.update_voice_dropdown(self.choosen_voice_country, self.choosen_voice_gender)
        print(self.choosen_voice_gender)

    def update_voice_dropdown(self, selected_country = None, selected_gender = None):
        self.filtered_voices = []

        for data in self.all_voices_with_country_and_gender:
            match_country = (selected_country is None or data['Country'] == selected_country)
            match_gender = (selected_gender is None or data['Gender'] == selected_gender)
        
            if match_country and match_gender:
                self.filtered_voices.append(data['Voice'])

        print(self.filtered_voices)
        
        self.optionmenu_dropdown.configure(values=self.filtered_voices)
        self.optionmenu.set("Choose voice")
        self.choosen_voice = None

    def get_column_index(self):
        input_text = self.input_column_index.get()
        
        try:
            self.column_index = int(input_text) 
            print(f"Input: {input_text}")
            self.btn_transalte_input_column.configure(state="normal")
        except ValueError:
            CTkMessagebox(title="Value Error", message="This must be integer", icon="cancel")
        
    def check_queue_loop(self):
        try:
            while True:
                message = self.communication_queue.get_nowait()
                print(message)
                if message['type'] == "progress":
                    self.update_progresbar(message)
                elif message['type'] == "done":
                    self.progressbar.pack_forget()
                    CTkMessagebox(title="Sukces", message="Generowanie dźwięku zakończone!", icon="check")
        except queue.Empty:
            pass
        finally:
            self.after(100, self.check_queue_loop)

    def update_progresbar(self, data):
        if self.start_progressBar:
            value = data['value']
            self.progressbar.set(value)

    def print_progressbar(self):
        self.progressbar = customtkinter.CTkProgressBar(self, width=300)
        self.progressbar.pack(pady=20)
        self.progressbar.set(0)


    def column_text_to_speech(self):
        try:
            if self.choosen_voice is None:
                raise ValueError

            self.print_progressbar()
            self.start_progressBar = True
            self.audiogenerator.start_generation(self.column_index, self.filepath, self.csv_name, self.choosen_voice)

        except ValueError:
            CTkMessagebox(title="Value Error", message="Choose voice first", icon="cancel")

   