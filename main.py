# External modules
import sys
from colorama import Fore, Style
import os
from tkinter import *
from tkinter import filedialog as fd
from datetime import datetime

# Internal modules
import SampleReader
import LLMOrganizer
import FunctionalityTester
import AdapterInit
import ModeInit
import Saver


def printM(message):
    print(Fore.BLUE + "Main> " + Style.RESET_ALL + message)

class Main:
    current_dir = os.getcwd()
    name = """
    ____   _____   ____   ___   ____  _   _   _____   ____    
    |  _ \ | ____| / ___| |_ _| |  _ \| | | | | ____| |  _ \   
    | | | ||  _|  | |      | |  | |_) | |_| | |  _|   | |_) |  
    | |_| || |___ | |___ _ | | _|  __/|  _  |_| |___ _|  _ < _ 
    |____(_)_____(_)____(_)___(_)_| (_)_| |_(_)_____(_)_| \_(_)
                                                                                                                                        
    """
    samples = []
    list_of_adapters = []
    list_of_modes = []
    LLMOrg = None
    FTester = None

    def get_selected_mode(self, selected_name):
        for mode in self.list_of_modes:
            if mode.name == selected_name:
                return mode
        return None 

    def __init__(self):
        print(self.name)
        printM("Starting up...")
        printM("Init Adapters...")
        adapters = AdapterInit.AdapterInit()
        self.list_of_adapters = adapters.init_adapters()
        list_ext = []
        for adapter in self.list_of_adapters:
            list_ext.append(adapter.fileEx)

        printM("Init Modes...")
        modes = ModeInit.ModeInit()
        self.list_of_modes = modes.init_modes()
        list_ext = []
        for mode in self.list_of_modes:
            list_ext.append("py")

        printM("Reading samples...")
        self.SReader = SampleReader.SampleReader()
        self.samples = []

        printM("Calling LLM-Api...")
        self.LLMOrg = LLMOrganizer.LLMOrganizer()
        self.LLMOrg.init_apis()

        printM("Init FunctionalityTester...")
        self.FTester = FunctionalityTester.FunctionalityTester()

        printM("Init Saver...")
        self.SaverOrganizer = Saver.Saver()

    def draw(self):
        def open_file():
            printM("Try to open old save...")
            filetypes = (
                ('text files', '*.json'),
                ('All files', '*.*')
            )

            try:
                filepath = fd.askopenfilename(filetypes=filetypes, initialdir=(os.getcwd() + "/Saves"))
                print("Path set to: " + filepath)
                if(filepath != None and filepath != ""):
                    loaded = self.SaverOrganizer.load_objects(filepath, self.list_of_adapters)
                    self.samples = loaded[1]
                    loadSave(((filepath).split("/")[-1]), loaded[0], loaded[2])
            except Exception as e:
                print("Loading aborted.")
                print(str(e))
            
        def loadSave(name, mode, config):
            printM("Loading old save...")
            usedLLM = {}

            print("Checking status of samples...")
            for sample in self.samples:
                for deobj in sample.de_objects:
                    if deobj.deobfuscated_content == None and deobj.ticket != None and deobj.used_LLM not in usedLLM:
                        usedLLM[str(deobj.used_LLM)] = deobj.ticket
            print(Fore.GREEN + "Found " + str(len(usedLLM)) + " waiting samples" + Style.RESET_ALL)

            print("Calling llm apis...")
            for llm in usedLLM:
                self.samples = (next((LLMapi for LLMapi in self.LLMOrg.apis if LLMapi.name == str(llm)), None)).checkStatus(usedLLM[llm], self.samples)

            printM("Saving changes...")
            save_path = self.current_dir + "/Saves/" + name
            mode = self.get_selected_mode(mode)
            self.SaverOrganizer.save_objects(self.samples,save_path, mode, config)
            mode.endscreen(root, self.samples, self.FTester, config[0], config[1], config[2])


        def run(mode, expected_ouput, obf_tec, llm_temperature):
            printM("Running mode...")
            self.samples = self.SReader.read_samples(self.list_of_adapters)
            mode.calculate(self.samples, obf_tec, self.LLMOrg, self.FTester, expected_ouput, llm_temperature)
            save_name = "save" + datetime.now().strftime('%Y_%m_%d_%H_%M_%S')
            save_path = self.current_dir + "/Saves/" + save_name + ".json"
            print("The time is: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            self.SaverOrganizer.save_objects(self.samples,save_path,mode,[expected_ouput, obf_tec, llm_temperature])
            mode.endscreen(root, self.samples, self.FTester, expected_ouput, obf_tec, llm_temperature)


        def configuration_menu():
            configuration_window = Toplevel(root)
            configuration_window.title("Configuration menu")
            configuration_window.geometry("300x700")
            configuration_window.resizable(False, False)
            Frame(configuration_window, height=10).pack() 

            # Dropdown option menu
            Label(configuration_window, text="Mode:").pack(anchor='w', padx=10)
            selected_option = StringVar(value="Mode:")
            options = [mode.name for mode in self.list_of_modes]
            dropdown = OptionMenu(configuration_window, selected_option, *options)
            dropdown.pack(pady=10)
            selected_option.set(options[0])

            # Text input for searching ouput of functional samples
            Label(configuration_window, text="Expected sample output:").pack(anchor='w', padx=10)
            exc_output = StringVar()
            output = Entry(configuration_window, textvariable=exc_output, width=20)
            output.pack(pady=10)
            exc_output.set("42")

            # Options menu for the choosen obfuscation technique
            options_frame = LabelFrame(configuration_window, text="Obfuscation techniques", padx=5, pady=10)
            options_frame.pack(padx=20, pady=20, fill="both")
            dead_code = IntVar()
            copy_methods = IntVar()
            renaming = IntVar()
            opaque_predicates = IntVar()
            dead_code.set(1)
            copy_methods.set(1)
            renaming.set(1)
            opaque_predicates.set(1)
            Checkbutton(options_frame, text="Dead-Code Insertion", variable=dead_code).pack(anchor='w')
            Checkbutton(options_frame, text="Method copying", variable=copy_methods).pack(anchor='w')
            Checkbutton(options_frame, text="Renaming", variable=renaming).pack(anchor='w')
            Checkbutton(options_frame, text="Opaque predicates", variable=opaque_predicates).pack(anchor='w')

            # Scaling the Model temperature
            Label(configuration_window, text="Model temperature:").pack(anchor='w', padx=10)
            scale = Scale(configuration_window, from_=0.0, to=1.0, resolution=0.1, orient=HORIZONTAL)
            scale.set(0.5)
            scale.pack(fill=X, padx=10, pady=5)

            # Start Button
            Button(configuration_window, text="Start", command=lambda: run(self.get_selected_mode(selected_option.get()), output.get(), {"Dead-Code Insertion": dead_code.get(), "Method copying": copy_methods.get(), "Renaming": renaming.get(), "Opaque predicates": opaque_predicates.get()}, scale.get())).pack(pady=20)


        def show_readme():
            try:
                with open("README.md", "r") as f:
                    content = f.read()
            except FileNotFoundError:
                content = "README file not found."

            # Create a new window
            readme_window = Toplevel()
            readme_window.title("About")
            text_area = Text(readme_window, wrap="word", width=80, height=25)
            text_area.insert(END, content)
            text_area.config(state="disabled")
            text_area.pack(side="left", fill="both", expand=True)
            scrollbar = Scrollbar(readme_window, command=text_area.yview)
            scrollbar.pack(side="right", fill="y")
            text_area.config(yscrollcommand=scrollbar.set)

        
        # Root window
        root = Tk()
        root.geometry('700x300')
        root.resizable(False, False)
        root.title('D.E.C.I.P.H.E.R.')
        label = Label(root, text=self.name, font=("Courier", 14), justify=CENTER, fg="orange", bg="black")
        label.pack(expand=True)

        # Create the menubar
        menubar = Menu(root)
        root.config(menu=menubar)
        root.configure(bg="black")

        # Create the run menu
        file_menu = Menu(
            menubar,
            tearoff=0
        )

        # Add the run option
        menubar.add_cascade(
            label="Run",
            menu=file_menu
        )

        # Adding run sub-options
        file_menu.add_command(
            label='Start new',
            command=configuration_menu
        )
        file_menu.add_command(
            label='Open...',
            command=open_file
        )

        # Add exit option to close the program
        menubar.add_command(
            label="Exit",
            command=root.destroy
        )

        # Create the Help menu (opens the README)
        help_menu = Menu(
            menubar,
            tearoff=0
        )
        help_menu.add_command(
            label='About...',
            command=show_readme
        )
        menubar.add_cascade(
            label="Help",
            menu=help_menu
        )

        def on_close():
            try:
                root.quit()
                root.destroy()
                sys.exit()
            except:
                sys.exit()

        root.protocol("WM_DELETE_WINDOW", on_close)
        root.mainloop()

def main():
    window = Main()
    window.draw()

if __name__ == "__main__":
    main()