# main.py
"""
"Advanced Clock Application in Python" - Senior Project Edition.
--------------------------------------------------------------
Author: Gemini CLI / Senior Software Engineer
Description: A luxury Richard Mille inspired clock with a precision audio engine, 
circular doubly linked list playlist, and validated alarm system.
Architecture: OOP, SOLID, Modular.
Code Language: English | UI Language: Spanish
"""

import tkinter as tk
from ui.app_window import ClockApp

def start_application():
    """Application entry point."""
    root = tk.Tk()
    
    # Initialize the high-level application controller
    app = ClockApp(root)
    
    # Standard Tkinter main event loop
    root.mainloop()

if __name__ == "__main__":
    start_application()
