"""main_bridnet.py — BridNet Launch Entry Point"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    try: import flet as ft
    except ImportError: print("ERROR: pip install flet"); sys.exit(1)
    from gui.gui_app import App
    def start(page: ft.Page): app = App(page)
    ft.app(target=start, assets_dir="assets")

if __name__ == "__main__": main()
