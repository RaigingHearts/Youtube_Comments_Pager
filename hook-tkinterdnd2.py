"""PyInstaller hook to include tkinterdnd2's Tcl/Tk extension resources."""
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("tkinterdnd2")
