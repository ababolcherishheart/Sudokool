import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
import random
import copy
import json
import os

# Optional: For audio feedback
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# Sudoku puzzle generators (easy/medium/hard)
def generate_puzzle(difficulty):
    base = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    grid = [[0] * 9 for _ in range(9)]
    # Simple fill (for demo; real generator would use backtracking)
    for i in range(9):
        for j in range(9):
            grid[i][j] = (i * 3 + i // 3 + j) % 9 + 1
    random.shuffle(grid)
    # Remove cells based on difficulty
    removals = {'easy': 30, 'medium': 40, 'hard': 50}[difficulty]
    for _ in range(removals):
        i, j = random.randint(0, 8), random.randint(0, 8)
        grid[i][j] = 0
    return grid

class AccessibleSudokuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Accessible Sudoku")
        self.root.geometry("600x700")
        self.root.resizable(True, True)
        
        # Game state
        self.grid = generate_puzzle('easy')
        self.original = copy.deepcopy(self.grid)
        self.history = [copy.deepcopy(self.grid)]
        self.current_row, self.current_col = 0, 0
        self.difficulty = 'easy'
        
        # Accessibility settings
        self.settings = {
            'high_contrast': False,
            'audio': TTS_AVAILABLE,
            'haptic': True,
            'zoom_level': 1.0,
            'text_mode': False,
            'font_size': 'normal'
        }
        if TTS_AVAILABLE:
            self.tts = pyttsx3.init()
        else:
            self.tts = None
        
        # UI Elements
        self.create_menu()
        self.create_grid()
        self.create_controls()
        self.update_display()
        
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Game", menu=game_menu)
        game_menu.add_command(label="New Easy", command=lambda: self.new_game('easy'))
        game_menu.add_command(label="New Medium", command=lambda: self.new_game('medium'))
        game_menu.add_command(label="New Hard", command=lambda: self.new_game('hard'))
        game_menu.add_command(label="Save Puzzle", command=self.save_puzzle)
        game_menu.add_command(label="Load Puzzle", command=self.load_puzzle)
        game_menu.add_separator()
        game_menu.add_command(label="Quit", command=self.root.quit)
        
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=settings_menu)
        settings_menu.add_checkbutton(label="High Contrast", variable=tk.BooleanVar(value=self.settings['high_contrast']), command=self.toggle_high_contrast)
        settings_menu.add_checkbutton(label="Audio Feedback", variable=tk.BooleanVar(value=self.settings['audio']), command=self.toggle_audio)
        settings_menu.add_checkbutton(label="Haptic Feedback", variable=tk.BooleanVar(value=self.settings['haptic']), command=self.toggle_haptic)
        settings_menu.add_checkbutton(label="Text Mode", variable=tk.BooleanVar(value=self.settings['text_mode']), command=self.toggle_text_mode)
        settings_menu.add_command(label="Font Size", command=self.change_font_size)
        settings_menu.add_command(label="Zoom In", command=self.zoom_in)
        settings_menu.add_command(label="Zoom Out", command=self.zoom_out)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Tutorial", command=self.show_tutorial)
        
    def create_grid(self):
        self.grid_frame = tk.Frame(self.root)
        self.grid_frame.pack(pady=10)
        self.cells = []
        for i in range(9):
            row = []
            for j in range(9):
                cell = tk.Button(self.grid_frame, width=4, height=2, font=("Arial", 12), command=lambda r=i, c=j: self.select_cell(r, c))
                cell.grid(row=i, column=j, padx=1, pady=1)
                cell.config(relief="raised" if (i // 3 + j // 3) % 2 == 0 else "sunken")  # Patterns for regions
                row.append(cell)
            self.cells.append(row)
        
    def create_controls(self):
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)
        
        # Number buttons
        num_frame = tk.Frame(control_frame)
        num_frame.pack()
        for num in range(1, 10):
            btn = tk.Button(num_frame, text=str(num), width=4, command=lambda n=num: self.enter_number(n))
            btn.pack(side=tk.LEFT, padx=2)
        
        # Action buttons
        action_frame = tk.Frame(control_frame)
        action_frame.pack(pady=5)
        tk.Button(action_frame, text="Clear", command=self.clear_cell).pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="Hint", command=self.get_hint).pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="Undo", command=self.undo).pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="Check", command=self.check_grid).pack(side=tk.LEFT, padx=2)
        tk.Button(action_frame, text="Voice Input", command=self.voice_input).pack(side=tk.LEFT, padx=2)
        
        # Status label
        self.status_label = tk.Label(self.root, text="Select a cell and enter a number.", font=("Arial", 10))
        self.status_label.pack(pady=5)
        
    def update_display(self):
        font_size = 16 if self.settings['font_size'] == 'large' else 12
        bg_color = "black" if self.settings['high_contrast'] else "white"
        fg_color = "yellow" if self.settings['high_contrast'] else "black"
        self.root.config(bg=bg_color)
        for i in range(9):
            for j in range(9):
                cell = self.cells[i][j]
                value = self.grid[i][j]
                cell.config(text=str(value) if value != 0 else "", font=("Arial", font_size), bg=bg_color, fg=fg_color)
                if i == self.current_row and j == self.current_col:
                    cell.config(bg="lightblue")
                else:
                    cell.config(bg=bg_color)
        self.speak(f"Grid updated. Current cell: Row {self.current_row+1}, Column {self.current_col+1}")
        
    def select_cell(self, row, col):
        self.current_row, self.current_col = row, col
        self.update_display()
        self.vibrate()
        
    def enter_number(self, num):
        if self.original[self.current_row][self.current_col] == 0 and self.is_valid(self.current_row, self.current_col, num):
            self.grid[self.current_row][self.current_col] = num
            self.history.append(copy.deepcopy(self.grid))
            self.update_display()
            self.speak(f"Entered {num}")
            if self.check_win():
                messagebox.showinfo("Win!", "Puzzle solved!")
                self.speak("Puzzle solved!")
        else:
            self.show_error("Invalid entry")
            
    def clear_cell(self):
        if self.original[self.current_row][self.current_col] == 0:
            self.grid[self.current_row][self.current_col] = 0
            self.history.append(copy.deepcopy(self.grid))
            self.update_display()
            self.speak("Cell cleared")
            
    def get_hint(self):
        for i in range(9):
            for j in range(9):
                if self.grid[i][j] == 0:
                    for num in range(1, 10):
                        if self.is_valid(i, j, num):
                            self.grid[i][j] = num
                            self.history.append(copy.deepcopy(self.grid))
                            self.update_display()
                            self.speak(f"Hint: {num} in row {i+1}, column {j+1}")
                            return
                            
    def undo(self):
        if len(self.history) > 1:
            self.history.pop()
            self.grid = copy.deepcopy(self.history[-1])
            self.update_display()
            self.speak("Undid last move")
            
    def check_grid(self):
        errors = []
        for i in range(9):
            for j in range(9):
                if self.grid[i][j] != 0 and not self.is_valid(i, j, self.grid[i][j]):
                    errors.append((i, j))
        if not errors:
            self.speak("Grid is correct")
            messagebox.showinfo("Check", "Grid is correct!")
        else:
            self.show_error(f"Errors in cells: {errors}")
            
    def voice_input(self):
        command = simpledialog.askstring("Voice Input", "Say a command (e.g., 'Enter 5'):")
        if command and "enter" in command.lower():
            num = int(command.split()[-1])
            self.enter_number(num)
            
    def is_valid(self, row, col, num):
        for x in range(9):
            if self.grid[row][x] == num or self.grid[x][col] == num:
                return False
        start_row, start_col = 3 * (row // 3), 3 * (col // 3)
        for i in range(3):
            for j in range(3):
                if self.grid[start_row + i][start_col + j] == num:
                    return False
        return True
        
    def check_win(self):
        return all(self.grid[i][j] != 0 and self.is_valid(i, j, self.grid[i][j]) for i in range(9) for j in range(9))
        
    def new_game(self, difficulty):
        self.difficulty = difficulty
        self.grid = generate_puzzle(difficulty)
        self.original = copy.deepcopy(self.grid)
        self.history = [copy.deepcopy(self.grid)]
        self.update_display()
        
    def save_puzzle(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if file_path:
            with open(file_path, 'w') as f:
                json.dump({'grid': self.grid, 'original': self.original, 'difficulty': self.difficulty}, f)
                
    def load_puzzle(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if file_path:
            with open(file_path, 'r') as f:
                data = json.load(f)
                self.grid = data['grid']
                self.original = data['original']
                self.difficulty = data['difficulty']
                self.history = [copy.deepcopy(self.grid)]
                self.update_display()
                
    def toggle_high_contrast(self):
        self.settings['high_contrast'] = not self.settings['high_contrast']
        self.update_display()
        
    def toggle_audio(self):
        self.settings['audio'] = not self.settings['audio']
        
    def toggle_haptic(self):
        self.settings['haptic'] = not self.settings['haptic']
        
    def toggle_text_mode(self):
        self.settings['text_mode'] = not self.settings['text_mode']
        if self.settings['text_mode']:
            self.show_text_mode()
        else:
            self.grid_frame.pack()
            
    def show_text_mode(self):
        text = "Text Mode:\n"
        for i in range(9):
            row = [str(x) if x != 0 else "Empty" for x in self.grid[i]]
            text += f"Row {i+1}: {', '.join(row)}\n"
        messagebox.showinfo("Text Mode", text)
        
    def change_font_size(self):
        self.settings['font_size'] = 'large' if self.settings['font_size'] == 'normal' else 'normal'
        self.update_display()
        
    def zoom_in(self):
        self.settings['zoom_level'] *= 1.2
        self.root.geometry(f"{int(600 * self.settings['zoom_level'])}x{int(700 * self.settings['zoom_level'])}")
        
    def zoom_out(self):
        self.settings['zoom_level'] /= 1.2
        self.root.geometry(f"{int(600 * self.settings['zoom_level'])}x{int(700 * self.settings['zoom_level'])}")
        
    def show_tutorial(self):
        tutorial = "Welcome to Accessible Sudoku! Fill the 9x9 grid with 1-9, no repeats in rows, columns, or 3x3 regions. Use mouse/keyboard to navigate. Enable accessibility in Settings. For help, check menus."
        self.speak(tutorial)
        messagebox.showinfo("Tutorial", tutorial)
        
    def speak(self, text):
        if self.settings['audio'] and self.tts:
            self.tts.say(text)
            self.tts.runAndWait()
        self.status_label.config(text=f"[Audio: {text}]")
        
    def vibrate(self):
        if self.settings['haptic']:
            self.status_label.config(text="[Haptic: Vibrate]")
            
    def show_error(self, msg):
        self.speak("Error: " + msg)
        messagebox.showerror("Error", msg)
        if self.settings['haptic']:
            self.status_label.config(text="[Haptic: Strong Vibrate]")

if __name__ == "__main__":
    root = tk.Tk()
    app = AccessibleSudokuApp(root)
    root.mainloop()
