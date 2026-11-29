# GUI entry point for YouTube Comments Pager.
import logging
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import main as pager

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None

logger = logging.getLogger(__name__)


class WarningCollector(logging.Handler):
    """Collect warnings produced during one GUI generation run."""

    def __init__(self):
        logging.Handler.__init__(self, level=logging.WARNING)
        self.messages = []

    def emit(self, record):
        message = record.getMessage()
        if "動画情報" in message or "チャンネル情報" in message:
            self.messages.append(self.format(record))


def discover_templates():
    """Return top-level HTML templates and choose the standard one by default."""
    if not os.path.isdir(pager.TEMPLATES_DIR):
        return []
    return sorted(
        name for name in os.listdir(pager.TEMPLATES_DIR)
        if name.lower().endswith(".html")
        and os.path.isfile(os.path.join(pager.TEMPLATES_DIR, name))
    )


class PagerApplication:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Comments Pager")
        self.root.minsize(560, 220)
        self.folder_var = tk.StringVar()
        self.template_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Rawデータフォルダを選択してください。")
        self.templates = discover_templates()

        outer = ttk.Frame(root, padding=16)
        outer.pack(fill=tk.BOTH, expand=True)

        ttk.Label(outer, text="動画データフォルダ").grid(row=0, column=0, sticky="w")
        path_entry = ttk.Entry(outer, textvariable=self.folder_var)
        path_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(6, 12))
        if DND_FILES is not None and hasattr(path_entry, 'drop_target_register'):
            path_entry.drop_target_register(DND_FILES)
            path_entry.dnd_bind("<<Drop>>", self.handle_drop)
        ttk.Button(outer, text="参照...", command=self.browse_folder).grid(
            row=1, column=1, sticky="ew", pady=(6, 12)
        )

        ttk.Label(outer, text="整形用テンプレート").grid(row=2, column=0, sticky="w")
        self.template_combo = ttk.Combobox(
            outer, textvariable=self.template_var, values=self.templates,
            state="readonly"
        )
        self.template_combo.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 12))
        if self.templates:
            default = "pager-template.html" if "pager-template.html" in self.templates else self.templates[0]
            self.template_var.set(default)
        else:
            self.template_combo.configure(state="disabled")
            self.status_var.set("templatesフォルダにHTMLテンプレートがありません。")
        if not hasattr(path_entry, 'drop_target_register'):
            self.status_var.set(self.status_var.get() + "（ドラッグ＆ドロップは未導入のため、参照ボタンを使用してください。）")

        ttk.Label(outer, textvariable=self.status_var, wraplength=520).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )
        self.generate_button = ttk.Button(
            outer, text="HTML生成", command=self.generate_html
        )
        self.generate_button.grid(row=5, column=0, columnspan=2, sticky="e")
        outer.columnconfigure(0, weight=1)

    def handle_drop(self, event):
        try:
            dropped_paths = self.root.tk.splitlist(event.data)
        except tk.TclError:
            messagebox.showerror("ドロップ内容", "ドロップされたパスを読み取れませんでした。", parent=self.root)
            return "break"
        folders = []
        ignored = []
        for path in dropped_paths:
            normalized = os.path.normpath(path.strip())
            if os.path.isdir(normalized):
                if normalized not in folders:
                    folders.append(normalized)
            else:
                ignored.append(path)

        if not folders:
            details = "\n".join(ignored[:5])
            if len(ignored) > 5:
                details += "\nほか{}件".format(len(ignored) - 5)
            message = "有効なフォルダがありません。フォルダをドロップしてください。"
            if details:
                message += "\n\n除外した項目:\n{}".format(details)
            messagebox.showerror("ドロップ内容", message, parent=self.root)
            return "break"
        elif len(folders) == 1:
            self.folder_var.set(folders[0])
            self.status_var.set("選択: {}".format(folders[0]))
        else:
            self.choose_dropped_folder(folders)

        if ignored:
            details = "\n".join(ignored[:5])
            if len(ignored) > 5:
                details += "\nほか{}件".format(len(ignored) - 5)
            messagebox.showwarning(
                "一部のドロップ項目を除外しました",
                "フォルダ以外、または存在しないパスは候補に含めませんでした。\n\n{}".format(details),
                parent=self.root
            )
            self.status_var.set(self.status_var.get() + "（無効なドロップ項目を除外）")
        return "break"

    def choose_dropped_folder(self, folders):
        dialog = tk.Toplevel(self.root)
        dialog.title("フォルダを選択")
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(dialog, text="ドロップされたフォルダが複数あります。使用するフォルダを選択してください。").pack(
            fill=tk.X, padx=12, pady=(12, 6)
        )
        listbox = tk.Listbox(dialog, width=90, height=min(8, len(folders)))
        listbox.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        for folder in folders:
            listbox.insert(tk.END, folder)
        listbox.selection_set(0)

        def accept(event=None):
            selection = listbox.curselection()
            if selection:
                selected = folders[selection[0]]
                self.folder_var.set(selected)
                self.status_var.set("選択: {}".format(selected))
                dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.pack(fill=tk.X, padx=12, pady=(6, 12))
        ttk.Button(buttons, text="選択", command=accept).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="キャンセル", command=dialog.destroy).pack(side=tk.RIGHT, padx=(0, 8))
        listbox.bind("<Double-Button-1>", accept)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.wait_window()

    def browse_folder(self):
        initial = self.folder_var.get().strip()
        if not os.path.isdir(initial):
            initial = pager.RAWDATA_DIR if os.path.isdir(pager.RAWDATA_DIR) else pager.APPLICATION_ROOT_DIR
        selected = filedialog.askdirectory(
            parent=self.root, initialdir=initial,
            title="動画データフォルダを選択してください"
        )
        if selected:
            self.folder_var.set(selected)
            self.status_var.set("選択: {}".format(selected))

    def generate_html(self):
        folder = self.folder_var.get().strip()
        template = self.template_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showerror("フォルダ確認", "有効なRawデータフォルダを選択してください。", parent=self.root)
            return
        if not template:
            messagebox.showerror("テンプレート確認", "HTMLテンプレートを選択してください。", parent=self.root)
            return

        self.generate_button.configure(state="disabled")
        self.status_var.set("HTMLを生成しています...")
        self.root.update_idletasks()
        warning_collector = WarningCollector()
        warning_collector.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        pager.logger.addHandler(warning_collector)
        try:
            output = pager.generate_from_folder(folder, template)
        except Exception as error:
            logger.exception("HTML生成に失敗しました")
            self.status_var.set("生成に失敗しました。ログを確認してください。")
            messagebox.showerror("HTML生成エラー", str(error), parent=self.root)
        else:
            if warning_collector.messages:
                warnings = list(dict.fromkeys(warning_collector.messages))
                warning_text = "\n".join(warnings[:8])
                if len(warnings) > 8:
                    warning_text += "\nほか{}件の警告".format(len(warnings) - 8)
                self.status_var.set("生成完了（警告あり）: {}".format(output))
                messagebox.showwarning(
                    "HTML生成完了（一部情報に警告）",
                    "HTMLは生成されましたが、一部情報に警告があります。\n\n{}\n\n出力: {}".format(
                        warning_text, output
                    ),
                    parent=self.root
                )
            else:
                self.status_var.set("生成完了: {}".format(output))
                messagebox.showinfo("HTML生成完了", "HTMLを生成しました。\n{}".format(output), parent=self.root)
        finally:
            pager.logger.removeHandler(warning_collector)
            warning_collector.close()
            self.generate_button.configure(state="normal")


def run_app():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    if TkinterDnD is not None:
        try:
            root = TkinterDnD.Tk()
        except (tk.TclError, RuntimeError) as error:
            logger.warning('TkDNDを初期化できません。参照ボタンを使用してください: %s', error)
            root = tk.Tk()
    else:
        root = tk.Tk()
    PagerApplication(root)
    root.mainloop()
