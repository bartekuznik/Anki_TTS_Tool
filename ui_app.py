import customtkinter as ctk
import asyncio
from tkinter import filedialog, Listbox, END, messagebox
from CTkMessagebox import CTkMessagebox
from pathlib import Path
import secrets
import random
from aiohttp import ClientResponseError

class UIApp(ctk.CTk):
    def __init__(self, edgetts, csvreader):
        super().__init__()
        self.geometry("600x600")
        self.edgetts = edgetts
        self.csvreader = csvreader

        #data from users
        self.csv_file = None
        self.filepath = None
        self.choosen_voice = None
        self.column_index = None

        self.all_voices = asyncio.run(edgetts.get_all_voices())
        self.build_ui()

    def build_ui(self):

        left_frame = ctk.CTkFrame(self, fg_color="transparent")
        left_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        right_frame = ctk.CTkFrame(self, fg_color="transparent")
        right_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)

        
        self.btn_search_file = ctk.CTkButton(left_frame, text="Search file...", command=self.wybierz_plik)
        self.btn_search_file.pack(pady=10, fill="x")

        self.btn_print_dataframe = ctk.CTkButton(left_frame, text="Print", command=self.print_data)
        self.btn_print_dataframe.pack(pady=10, fill="x")

        self.input_column_index = ctk.CTkEntry(left_frame, placeholder_text="Enter column index...")
        self.input_column_index.pack(pady=10, fill="x")

        self.btn_get_input_column_index = ctk.CTkButton(left_frame, text="Save column index", command=self.get_column_index, state="disabled")
        self.btn_get_input_column_index.pack(pady=10, fill="x")

        self.btn_transalte_input_column = ctk.CTkButton(left_frame, text="Generate audio", command=self.column_text_to_speech, state="disabled")
        self.btn_transalte_input_column.pack(pady=10, fill="x")

        
        self.combo_entry = ctk.CTkEntry(right_frame, placeholder_text="Wpisz aby szukać głosu...")
        self.combo_entry.pack(pady=(10, 0), fill="x")  
        self.combo_entry.bind("<KeyRelease>", self.check_key)
        self.combo_entry.bind("<FocusIn>", self.show_listbox)

        self.combo_listbox = Listbox(
            right_frame, 
            bg="#2e2e2e", 
            fg="white", 
            selectbackground="#1f538d", 
            highlightthickness=0,
            bd=0
        )
        self.combo_listbox.bind("<<ListboxSelect>>", self.select_item)
        self.update_listbox(self.all_voices)

    def wybierz_plik(self):
        filepath = filedialog.askopenfilename(title="Wybierz plik CSV do Anki",filetypes=[("Pliki CSV", "*.csv"), ("Wszystkie pliki", "*.*")])
        
        if filepath:
            self.filepath = filepath
            self.csv_name = Path(self.filepath).stem
            print(f"Wybrany plik: {self.filepath}")

        try:
            self.csvreader.df = self.csvreader.read_csv_file(self.filepath)
            self.btn_get_input_column_index.configure(state="normal")
        except ValueError:
            CTkMessagebox(title="Value Error", message="You must first choose file", icon="cancel")
            
    def print_data(self):
        print(self.csvreader.df)

    def update_listbox(self, data):
        self.combo_listbox.delete(0, END)  
        for item in data:
            self.combo_listbox.insert(END, item)  

    def check_key(self, event):
        typed = self.combo_entry.get()

        if typed == '':
            data = self.all_voices
        else:
            data = []
            for item in self.all_voices:
                if typed.lower() in item.lower():
                    data.append(item)

        self.update_listbox(data)

    def select_item(self, event):
        if self.combo_listbox.curselection():
            index = self.combo_listbox.curselection()[0]
            choosen_voice = self.combo_listbox.get(index)
            
            self.combo_entry.delete(0, END)
            self.combo_entry.insert(0, choosen_voice)
            self.choosen_voice = choosen_voice
            print(f"Wybrano głos lektora: {choosen_voice}")
            
            self.hide_listbox()  
            self.focus()         

    def show_listbox(self, event):
        self.update_listbox(self.all_voices)
        self.combo_listbox.pack(pady=(0, 20), padx=20, fill="both", expand=True)

    def hide_listbox(self):
        self.combo_listbox.pack_forget()

    def get_column_index(self):
        wpisany_tekst = self.input_column_index.get()
        
        try:
            self.column_index = int(wpisany_tekst) 
            print(f"Input: {wpisany_tekst}")
            self.btn_transalte_input_column.configure(state="normal")
        except ValueError:
            CTkMessagebox(title="Value Error", message="This must be integer", icon="cancel")

    def column_text_to_speech(self):
        try:
            if self.choosen_voice is None:
                raise ValueError
            
            asyncio.run(self.run_tts_generation())

        except ValueError:
            CTkMessagebox(title="Value Error", message="Choose voice first", icon="cancel")

    async def run_tts_generation(self):
        data = self.csvreader.get_choosen_column(self.column_index)   
            
        audio_path = self.edgetts.set_audio_directory(self.filepath)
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
            filename = f"{self.csv_name}_{count}_{random_suffix}.mp3"
            
            success = False
            retries = 0
            fatal_error = False

            while not success:
                try:
                    await self.edgetts.edge_tts_comunnicate(text_str, self.choosen_voice, audio_path, filename)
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

            if count % 40 == 0 and count > 0:
                long_pause = random.uniform(4.0, 7.0)
                print(f"[{count}/2800] Przetworzono partię danych. Złapanie oddechu na {long_pause:.2f}s...")
                await asyncio.sleep(long_pause)
            else:
                short_pause = random.uniform(1.9, 2.5)
                await asyncio.sleep(short_pause)

        original_column_name = self.csvreader.df.columns[self.column_index]
        new_audio_column_name = f"{original_column_name}_audio"
        print(new_audio_column_name)
        self.csvreader.generate_new_csv(generated_filenames, self.filepath, new_audio_column_name)

                

        
        