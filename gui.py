# GUI entry point for YouTube Comments Pager.
import logging
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import main as pager

logger = logging.getLogger(__name__)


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

        ttk.Label(outer, textvariable=self.status_var, wraplength=520).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )
        self.generate_button = ttk.Button(
            outer, text="HTML生成", command=self.generate_html
        )
        self.generate_button.grid(row=5, column=0, columnspan=2, sticky="e")
        outer.columnconfigure(0, weight=1)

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
        try:
            output = pager.generate_from_folder(folder, template)
        except Exception as error:
            logger.exception("HTML生成に失敗しました")
            self.status_var.set("生成に失敗しました。ログを確認してください。")
            messagebox.showerror("HTML生成エラー", str(error), parent=self.root)
        else:
            self.status_var.set("生成完了: {}".format(output))
            messagebox.showinfo("HTML生成完了", "HTMLを生成しました。\n{}".format(output), parent=self.root)
        finally:
            self.generate_button.configure(state="normal")


def run_app():
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    root = tk.Tk()
    PagerApplication(root)
    root.mainloop()
