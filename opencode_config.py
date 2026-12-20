#!/usr/bin/env python3
"""OpenCode Config - modern GUI to manage auth.json and opencode.json."""
import json
import shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

HOME = Path.home()
AUTH_PATH = HOME / ".local" / "share" / "opencode" / "auth.json"
GLOBAL_CONFIG = HOME / ".config" / "opencode" / "opencode.json"
PROJECT_CONFIG = Path.cwd() / "opencode.json"

# Clean modern palette
BG = "#F6F8FA"
SURFACE = "#FFFFFF"
BORDER = "#D0D7DE"
TEXT = "#1F2328"
MUTED = "#59636E"
ACCENT = "#0969DA"
ACCENT_HOVER = "#0550AE"
DANGER = "#CF222E"
SUCCESS = "#1A7F37"
WARN = "#9A6700"
ROW_ALT = "#F6F8FA"
SELECT_BG = "#DDF4FF"


def load_json(path: Path, default: dict) -> dict:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        messagebox.showerror("Read Error", f"Could not read {path}:\n{exc}")
    return default


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def mask_key(key: str) -> str:
    if not key:
        return "(empty)"
    if len(key) <= 6:
        return "•" * len(key)
    return f"{'•' * 8}{key[-4:]}"


class FormDialog(tk.Toplevel):
    """Reusable modern modal form dialog replacing sequential simpledialogs."""

    def __init__(self, parent, title: str, fields: list[dict]):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=SURFACE)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None
        self.vars: dict[str, tk.StringVar] = {}
        self.entries: dict[str, ttk.Widget] = {}

        body = ttk.Frame(self, style="Card.TFrame", padding=(20, 18, 20, 12))
        body.pack(fill="both", expand=True)

        first_widget = None
        for idx, spec in enumerate(fields):
            key = spec["key"]
            ttk.Label(body, text=spec["label"], style="CardLabel.TLabel").grid(
                row=idx * 2, column=0, columnspan=2, sticky="w", pady=(8 if idx else 0, 3)
            )
            var = tk.StringVar(value=spec.get("value", ""))
            self.vars[key] = var
            ftype = spec.get("type", "entry")

            if ftype == "combo":
                widget = ttk.Combobox(
                    body,
                    textvariable=var,
                    values=spec.get("values", []),
                    state="readonly" if spec.get("readonly") else "normal",
                    width=42,
                )
                widget.grid(row=idx * 2 + 1, column=0, columnspan=2, sticky="ew")
            elif ftype == "password":
                row_f = ttk.Frame(body, style="Card.TFrame")
                row_f.grid(row=idx * 2 + 1, column=0, columnspan=2, sticky="ew")
                widget = ttk.Entry(row_f, textvariable=var, show="•", width=36)
                widget.pack(side="left", fill="x", expand=True)
                toggle_var = tk.BooleanVar(value=False)

                def _toggle(w=widget, tv=toggle_var):
                    w.configure(show="" if tv.get() else "•")

                ttk.Checkbutton(
                    row_f, text="Show", variable=toggle_var, command=_toggle, style="Card.TCheckbutton"
                ).pack(side="left", padx=(8, 0))
            else:
                widget = ttk.Entry(body, textvariable=var, width=44)
                if spec.get("disabled"):
                    widget.state(["disabled"])
                widget.grid(row=idx * 2 + 1, column=0, columnspan=2, sticky="ew")

            self.entries[key] = widget
            if first_widget is None and not spec.get("disabled"):
                first_widget = widget

        self.error_var = tk.StringVar(value="")
        ttk.Label(body, textvariable=self.error_var, style="Error.TLabel").grid(
            row=len(fields) * 2, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )
        self.fields = fields

        footer = ttk.Frame(self, style="Card.TFrame", padding=(20, 8, 20, 16))
        footer.pack(fill="x")
        ttk.Button(footer, text="Cancel", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(footer, text="Save", style="Accent.TButton", command=self._submit).pack(side="right")

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

        self.update_idletasks()
        # Center over parent
        px = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(0, px)}+{max(0, py)}")

        if first_widget is not None:
            first_widget.focus_set()

    def _submit(self):
        out = {}
        for spec in self.fields:
            k = spec["key"]
            val = self.vars[k].get().strip() if spec.get("strip", True) else self.vars[k].get()
            if spec.get("required") and not val:
                self.error_var.set(f"{spec['label']} is required.")
                return
            out[k] = val
        self.result = out
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenCode Config")
        self.geometry("920x620")
        self.minsize(780, 500)
        self.configure(bg=BG)

        self.scope = tk.StringVar(value="global")
        self.dirty = False
        self.show_secrets = tk.BooleanVar(value=False)

        self.auth = load_json(AUTH_PATH, {})
        self.config = load_json(GLOBAL_CONFIG, {"$schema": "https://opencode.ai/config.json"})

        self._setup_styles()
        self._build_ui()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.refresh()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        base_font = ("Segoe UI", 10)
        bold_font = ("Segoe UI", 10, "bold")
        title_font = ("Segoe UI", 14, "bold")
        muted_font = ("Segoe UI", 9)

        style.configure(".", background=BG, foreground=TEXT, font=base_font)
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE)
        style.configure("Header.TFrame", background=SURFACE)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Title.TLabel", background=SURFACE, foreground=TEXT, font=title_font)
        style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED, font=muted_font)
        style.configure("Status.TLabel", background=SURFACE, foreground=MUTED, font=muted_font)
        style.configure("StatusDirty.TLabel", background=SURFACE, foreground=WARN, font=("Segoe UI", 9, "bold"))
        style.configure("StatusSaved.TLabel", background=SURFACE, foreground=SUCCESS, font=("Segoe UI", 9, "bold"))
        style.configure("CardLabel.TLabel", background=SURFACE, foreground=TEXT, font=bold_font)
        style.configure("CardHint.TLabel", background=SURFACE, foreground=MUTED, font=muted_font)
        style.configure("Error.TLabel", background=SURFACE, foreground=DANGER, font=muted_font)

        style.configure("Card.TCheckbutton", background=SURFACE, foreground=TEXT)
        style.configure("Header.TRadiobutton", background=SURFACE, foreground=TEXT, font=base_font)

        # Buttons
        style.configure("TButton", padding=(12, 6), borderwidth=1, relief="solid", background=SURFACE, foreground=TEXT)
        style.map("TButton", background=[("active", "#EAECEF"), ("disabled", "#F6F8FA")], foreground=[("disabled", "#8C959F")])

        style.configure("Accent.TButton", padding=(14, 6), borderwidth=0, background=ACCENT, foreground="#FFFFFF", font=bold_font)
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#94C2F8")])

        style.configure("Danger.TButton", padding=(12, 6), borderwidth=1, background=SURFACE, foreground=DANGER)
        style.map("Danger.TButton", background=[("active", "#FFEBE9")], foreground=[("disabled", "#8C959F")])

        # Notebook tabs
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 8), background="#EAECEF", foreground=MUTED, borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", SURFACE)], foreground=[("selected", TEXT)], font=[("selected", bold_font)])

        # Treeview
        style.configure(
            "Treeview",
            background=SURFACE,
            fieldbackground=SURFACE,
            foreground=TEXT,
            rowheight=32,
            borderwidth=0,
            font=base_font,
        )
        style.configure(
            "Treeview.Heading",
            background="#F3F4F6",
            foreground=MUTED,
            font=("Segoe UI", 9, "bold"),
            padding=(10, 8),
            borderwidth=0,
        )
        style.map("Treeview", background=[("selected", SELECT_BG)], foreground=[("selected", TEXT)])
        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

        # Entry & Combobox
        style.configure("TEntry", padding=(8, 6), fieldbackground=SURFACE, bordercolor=BORDER)
        style.configure("TCombobox", padding=(8, 5), fieldbackground=SURFACE, bordercolor=BORDER)

    def _build_ui(self):
        # Top Header Bar
        header_outer = tk.Frame(self, bg=BORDER)
        header_outer.pack(fill="x")
        header = ttk.Frame(header_outer, style="Header.TFrame", padding=(20, 14))
        header.pack(fill="x", pady=(0, 1))

        left = ttk.Frame(header, style="Header.TFrame")
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="OpenCode Config", style="Title.TLabel").pack(anchor="w")
        self.path_var = tk.StringVar()
        ttk.Label(left, textvariable=self.path_var, style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

        right = ttk.Frame(header, style="Header.TFrame")
        right.pack(side="right")

        scope_frame = ttk.Frame(right, style="Header.TFrame")
        scope_frame.pack(side="left", padx=(0, 16))
        ttk.Radiobutton(
            scope_frame, text="Global", variable=self.scope, value="global",
            style="Header.TRadiobutton", command=self._on_scope_change
        ).pack(side="left", padx=(0, 8))
        ttk.Radiobutton(
            scope_frame, text="Project", variable=self.scope, value="project",
            style="Header.TRadiobutton", command=self._on_scope_change
        ).pack(side="left")

        ttk.Button(right, text="Reload", command=self._on_reload).pack(side="left", padx=(0, 8))
        ttk.Button(right, text="Save Changes", style="Accent.TButton", command=self.save).pack(side="left")

        # Main Notebook Container
        container = ttk.Frame(self, padding=(20, 16, 20, 10))
        container.pack(fill="both", expand=True)

        self.nb = ttk.Notebook(container)
        self.nb.pack(fill="both", expand=True)

        self.tab_providers = self._make_card_tab("Providers")
        self.tab_models = self._make_card_tab("Models")
        self.tab_auth = self._make_card_tab("Credentials")
        self.tab_defaults = self._make_card_tab("Defaults")

        self._build_providers_tab()
        self._build_models_tab()
        self._build_auth_tab()
        self._build_defaults_tab()

        # Bottom Status Bar
        status_outer = tk.Frame(self, bg=BORDER)
        status_outer.pack(fill="x", side="bottom")
        status_bar = ttk.Frame(status_outer, style="Header.TFrame", padding=(20, 8))
        status_bar.pack(fill="x", pady=(1, 0))

        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(status_bar, textvariable=self.status_var, style="Status.TLabel")
        self.status_label.pack(side="left")
        footer_right = ttk.Frame(status_bar, style="Header.TFrame")
        footer_right.pack(side="right")
        ttk.Label(
            footer_right,
            text="Double-click row to edit  •  Backups saved as .bak",
            style="Muted.TLabel",
        ).pack(side="left", padx=(0, 12))
        ttk.Button(footer_right, text="Save Changes", style="Accent.TButton", command=self.save).pack(side="left")

    def _make_card_tab(self, title: str) -> ttk.Frame:
        outer = ttk.Frame(self.nb, style="Card.TFrame", padding=16)
        self.nb.add(outer, text=title)
        return outer

    def _make_table(self, parent, columns: list[tuple[str, str, int]], on_edit, on_delete):
        frame = tk.Frame(parent, bg=BORDER)
        frame.pack(fill="both", expand=True, pady=(10, 12))
        inner = tk.Frame(frame, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        col_ids = [c[0] for c in columns]
        tree = ttk.Treeview(inner, columns=col_ids, show="headings", selectmode="browse")
        for cid, heading, width in columns:
            tree.heading(cid, text=heading, anchor="w")
            tree.column(cid, width=width, anchor="w", stretch=True)

        tree.tag_configure("alt", background=ROW_ALT)
        sb = ttk.Scrollbar(inner, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        tree.bind("<Double-1>", lambda _e: on_edit())
        tree.bind("<Delete>", lambda _e: on_delete())
        return tree

    def _build_providers_tab(self):
        top = ttk.Frame(self.tab_providers, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Configured Providers", style="CardLabel.TLabel").pack(side="left")
        ttk.Label(top, text="Manage API endpoints and SDK adapters", style="CardHint.TLabel").pack(side="left", padx=(10, 0))

        self.prov_list = self._make_table(
            self.tab_providers,
            [("name", "Provider Name", 180), ("baseURL", "Base URL", 380), ("npm", "npm Package", 220)],
            self.edit_provider,
            self.remove_provider,
        )

        btns = ttk.Frame(self.tab_providers, style="Card.TFrame")
        btns.pack(fill="x")
        ttk.Button(btns, text="+ Add Provider", style="Accent.TButton", command=self.add_provider).pack(side="left")
        self.prov_edit_btn = ttk.Button(btns, text="Edit", command=self.edit_provider)
        self.prov_edit_btn.pack(side="left", padx=(8, 0))
        self.prov_del_btn = ttk.Button(btns, text="Remove", style="Danger.TButton", command=self.remove_provider)
        self.prov_del_btn.pack(side="left", padx=(8, 0))
        self.prov_list.bind("<<TreeviewSelect>>", lambda _e: self._sync_selection_buttons())

    def _build_models_tab(self):
        top = ttk.Frame(self.tab_models, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Models", style="CardLabel.TLabel").pack(side="left")
        ttk.Label(top, text="Map model IDs and display names to providers", style="CardHint.TLabel").pack(side="left", padx=(10, 0))

        self.model_list = self._make_table(
            self.tab_models,
            [("prov", "Provider", 180), ("id", "Model ID", 320), ("name", "Display Name", 280)],
            self.edit_model,
            self.remove_model,
        )

        btns = ttk.Frame(self.tab_models, style="Card.TFrame")
        btns.pack(fill="x")
        ttk.Button(btns, text="+ Add Model", style="Accent.TButton", command=self.add_model).pack(side="left")
        self.model_edit_btn = ttk.Button(btns, text="Edit", command=self.edit_model)
        self.model_edit_btn.pack(side="left", padx=(8, 0))
        self.model_del_btn = ttk.Button(btns, text="Remove", style="Danger.TButton", command=self.remove_model)
        self.model_del_btn.pack(side="left", padx=(8, 0))
        self.model_list.bind("<<TreeviewSelect>>", lambda _e: self._sync_selection_buttons())

    def _build_auth_tab(self):
        top = ttk.Frame(self.tab_auth, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Credentials (auth.json)", style="CardLabel.TLabel").pack(side="left")
        ttk.Checkbutton(
            top, text="Reveal keys", variable=self.show_secrets,
            command=self.refresh, style="Card.TCheckbutton"
        ).pack(side="right")

        self.auth_list = self._make_table(
            self.tab_auth,
            [("name", "Provider", 220), ("key", "API Key", 420), ("type", "Type", 140)],
            self.edit_auth,
            self.remove_auth,
        )

        btns = ttk.Frame(self.tab_auth, style="Card.TFrame")
        btns.pack(fill="x")
        ttk.Button(btns, text="+ Add Credential", style="Accent.TButton", command=self.add_auth).pack(side="left")
        self.auth_edit_btn = ttk.Button(btns, text="Edit", command=self.edit_auth)
        self.auth_edit_btn.pack(side="left", padx=(8, 0))
        self.auth_del_btn = ttk.Button(btns, text="Remove", style="Danger.TButton", command=self.remove_auth)
        self.auth_del_btn.pack(side="left", padx=(8, 0))
        self.auth_list.bind("<<TreeviewSelect>>", lambda _e: self._sync_selection_buttons())

    def _build_defaults_tab(self):
        form = ttk.Frame(self.tab_defaults, style="Card.TFrame", padding=(4, 8))
        form.pack(fill="x", anchor="n")

        ttk.Label(form, text="Default Models", style="CardLabel.TLabel").pack(anchor="w")
        ttk.Label(
            form,
            text="Choose a configured provider/model or type a custom identifier. Changes mark the config as unsaved.",
            style="CardHint.TLabel",
        ).pack(anchor="w", pady=(2, 18))

        ttk.Label(form, text="Primary model (model)", style="CardLabel.TLabel").pack(anchor="w", pady=(0, 4))
        self.model_var = tk.StringVar()
        self.model_combo = ttk.Combobox(form, textvariable=self.model_var, width=56)
        self.model_combo.pack(fill="x", pady=(0, 16))
        self.model_var.trace_add("write", lambda *_: self._mark_dirty_from_defaults())

        ttk.Label(form, text="Small / fast model (small_model)", style="CardLabel.TLabel").pack(anchor="w", pady=(0, 4))
        self.small_var = tk.StringVar()
        self.small_combo = ttk.Combobox(form, textvariable=self.small_var, width=56)
        self.small_combo.pack(fill="x", pady=(0, 18))
        self.small_var.trace_add("write", lambda *_: self._mark_dirty_from_defaults())

        self._loading_defaults = False

        btn_row = ttk.Frame(form, style="Card.TFrame")
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Apply Defaults", style="Accent.TButton", command=self.apply_defaults).pack(side="left")

    def _bind_shortcuts(self):
        self.bind("<Control-s>", lambda _e: self.save())
        self.bind("<Command-s>", lambda _e: self.save())

    def config_path(self) -> Path:
        return GLOBAL_CONFIG if self.scope.get() == "global" else PROJECT_CONFIG

    def providers(self) -> dict:
        # Bug fix: ensure "provider" exists in config dict rather than returning a detached {}
        return self.config.setdefault("provider", {})

    def _set_dirty(self, dirty: bool, message: str | None = None):
        self.dirty = dirty
        prefix = "* " if dirty else ""
        self.title(f"{prefix}OpenCode Config")
        if message:
            self.status_var.set(message)
        elif dirty:
            self.status_var.set("Unsaved changes")
        else:
            self.status_var.set("All changes saved")

        if dirty:
            self.status_label.configure(style="StatusDirty.TLabel")
        elif "Saved" in self.status_var.get() or "All changes saved" in self.status_var.get():
            self.status_label.configure(style="StatusSaved.TLabel")
        else:
            self.status_label.configure(style="Status.TLabel")

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        return messagebox.askyesno(
            "Unsaved Changes",
            "You have unsaved changes. Discard them and continue?",
            icon="warning",
        )

    def _on_scope_change(self):
        target = self.scope.get()
        if not self._confirm_discard():
            # Revert radio selection without reloading
            self.scope.set("project" if target == "global" else "global")
            return
        self.reload()

    def _on_reload(self):
        if self._confirm_discard():
            self.reload()

    def _on_close(self):
        if self._confirm_discard():
            self.destroy()

    def _mark_dirty_from_defaults(self):
        if getattr(self, "_loading_defaults", False):
            return
        if (
            self.model_var.get() != self.config.get("model", "")
            or self.small_var.get() != self.config.get("small_model", "")
        ):
            self._set_dirty(True, "Defaults modified — click Save Changes to write to disk")

    def _sync_selection_buttons(self):
        for tree, e_btn, d_btn in (
            (self.prov_list, self.prov_edit_btn, self.prov_del_btn),
            (self.model_list, self.model_edit_btn, self.model_del_btn),
            (self.auth_list, self.auth_edit_btn, self.auth_del_btn),
        ):
            has_sel = bool(tree.selection())
            state = ["!disabled"] if has_sel else ["disabled"]
            e_btn.state(state)
            d_btn.state(state)

    def reload(self):
        self.config = load_json(self.config_path(), {"$schema": "https://opencode.ai/config.json"})
        self.auth = load_json(AUTH_PATH, {})
        self.refresh()
        self._set_dirty(False, f"Loaded {self.scope.get()} configuration")

    def refresh(self):
        self.path_var.set(f"Config: {self.config_path()}   •   Auth: {AUTH_PATH}")

        for tree in (self.prov_list, self.model_list, self.auth_list):
            tree.delete(*tree.get_children())

        provs = self.config.get("provider", {})
        for idx, (name, p) in enumerate(provs.items()):
            tag = ("alt",) if idx % 2 else ()
            self.prov_list.insert(
                "", "end",
                values=(name, p.get("options", {}).get("baseURL", ""), p.get("npm", "")),
                tags=tag,
            )

        m_idx = 0
        model_choices = []
        for pname, p in provs.items():
            for mid, m in p.get("models", {}).items():
                tag = ("alt",) if m_idx % 2 else ()
                self.model_list.insert("", "end", values=(pname, mid, m.get("name", "")), tags=tag)
                model_choices.append(f"{pname}/{mid}")
                m_idx += 1

        for idx, (name, a) in enumerate(self.auth.items()):
            tag = ("alt",) if idx % 2 else ()
            raw_key = a.get("key", "")
            display_key = raw_key if self.show_secrets.get() else mask_key(raw_key)
            self.auth_list.insert("", "end", values=(name, display_key, a.get("type", "api")), tags=tag)

        self._loading_defaults = True
        self.model_combo["values"] = model_choices
        self.small_combo["values"] = model_choices
        self.model_var.set(self.config.get("model", ""))
        self.small_var.set(self.config.get("small_model", ""))
        self._loading_defaults = False

        self._sync_selection_buttons()

    def save(self):
        m_val = self.model_var.get().strip()
        s_val = self.small_var.get().strip()
        if m_val:
            self.config["model"] = m_val
        elif "model" in self.config:
            del self.config["model"]
        if s_val:
            self.config["small_model"] = s_val
        elif "small_model" in self.config:
            del self.config["small_model"]

        save_json(self.config_path(), self.config)
        save_json(AUTH_PATH, self.auth)
        self._set_dirty(False, f"Saved to {self.config_path().name} and auth.json")

    # ---- Providers ----
    def add_provider(self):
        dlg = FormDialog(self, "Add Provider", [
            {"key": "name", "label": "Provider Name", "required": True},
            {"key": "baseURL", "label": "Base URL (e.g. https://api.openai.com/v1)"},
            {"key": "npm", "label": "npm Package", "value": "@ai-sdk/openai-compatible", "required": True},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        name = dlg.result["name"]
        provs = self.providers()
        if name in provs:
            messagebox.showwarning("Duplicate", f"Provider '{name}' already exists.")
            return
        provs[name] = {
            "npm": dlg.result["npm"],
            "name": name,
            "options": {"baseURL": dlg.result["baseURL"]},
            "models": {},
        }
        self._set_dirty(True, f"Added provider '{name}'")
        self.refresh()

    def edit_provider(self):
        sel = self.prov_list.selection()
        if not sel:
            return
        name = self.prov_list.item(sel[0])["values"][0]
        p = self.providers()[name]
        dlg = FormDialog(self, f"Edit Provider — {name}", [
            {"key": "name", "label": "Provider Name", "value": name, "disabled": True},
            {"key": "baseURL", "label": "Base URL", "value": p.get("options", {}).get("baseURL", "")},
            {"key": "npm", "label": "npm Package", "value": p.get("npm", "@ai-sdk/openai-compatible"), "required": True},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        p.setdefault("options", {})["baseURL"] = dlg.result["baseURL"]
        p["npm"] = dlg.result["npm"]
        self._set_dirty(True, f"Updated provider '{name}'")
        self.refresh()

    def remove_provider(self):
        sel = self.prov_list.selection()
        if not sel:
            return
        name = self.prov_list.item(sel[0])["values"][0]
        if not messagebox.askyesno("Confirm Remove", f"Remove provider '{name}' and all its models?"):
            return
        del self.providers()[name]
        self._set_dirty(True, f"Removed provider '{name}'")
        self.refresh()

    # ---- Models ----
    def add_model(self):
        prov_names = list(self.config.get("provider", {}).keys())
        if not prov_names:
            messagebox.showinfo("No Providers", "Add a provider first before adding models.")
            return
        dlg = FormDialog(self, "Add Model", [
            {"key": "prov", "label": "Provider", "type": "combo", "values": prov_names, "value": prov_names[0], "readonly": True, "required": True},
            {"key": "id", "label": "Model ID", "required": True},
            {"key": "name", "label": "Display Name (optional)"},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        prov, mid = dlg.result["prov"], dlg.result["id"]
        mname = dlg.result["name"] or mid
        self.providers()[prov].setdefault("models", {})[mid] = {"name": mname}
        self._set_dirty(True, f"Added model '{mid}' to '{prov}'")
        self.refresh()

    def edit_model(self):
        sel = self.model_list.selection()
        if not sel:
            return
        prov, mid, _ = self.model_list.item(sel[0])["values"]
        current = self.providers()[prov]["models"][mid].get("name", "")
        dlg = FormDialog(self, f"Edit Model — {mid}", [
            {"key": "prov", "label": "Provider", "value": prov, "disabled": True},
            {"key": "id", "label": "Model ID", "value": mid, "disabled": True},
            {"key": "name", "label": "Display Name", "value": current, "required": True},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        self.providers()[prov]["models"][mid]["name"] = dlg.result["name"]
        self._set_dirty(True, f"Updated model '{mid}'")
        self.refresh()

    def remove_model(self):
        sel = self.model_list.selection()
        if not sel:
            return
        prov, mid, _ = self.model_list.item(sel[0])["values"]
        if not messagebox.askyesno("Confirm Remove", f"Remove model '{mid}' from '{prov}'?"):
            return
        del self.providers()[prov]["models"][mid]
        self._set_dirty(True, f"Removed model '{mid}'")
        self.refresh()

    # ---- Credentials ----
    def add_auth(self):
        prov_names = list(self.config.get("provider", {}).keys())
        dlg = FormDialog(self, "Add Credential", [
            {"key": "name", "label": "Provider Name", "type": "combo", "values": prov_names, "required": True},
            {"key": "key", "label": "API Key", "type": "password", "required": True},
            {"key": "type", "label": "Type", "value": "api", "required": True},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        name = dlg.result["name"]
        self.auth[name] = {"type": dlg.result["type"], "key": dlg.result["key"]}
        self._set_dirty(True, f"Added credential for '{name}'")
        self.refresh()

    def edit_auth(self):
        sel = self.auth_list.selection()
        if not sel:
            return
        name = self.auth_list.item(sel[0])["values"][0]
        entry = self.auth[name]
        dlg = FormDialog(self, f"Edit Credential — {name}", [
            {"key": "name", "label": "Provider Name", "value": name, "disabled": True},
            {"key": "key", "label": "API Key", "type": "password", "value": entry.get("key", ""), "required": True},
            {"key": "type", "label": "Type", "value": entry.get("type", "api"), "required": True},
        ])
        self.wait_window(dlg)
        if not dlg.result:
            return
        entry["key"] = dlg.result["key"]
        entry["type"] = dlg.result["type"]
        self._set_dirty(True, f"Updated credential for '{name}'")
        self.refresh()

    def remove_auth(self):
        sel = self.auth_list.selection()
        if not sel:
            return
        name = self.auth_list.item(sel[0])["values"][0]
        if not messagebox.askyesno("Confirm Remove", f"Remove credential for '{name}'?"):
            return
        del self.auth[name]
        self._set_dirty(True, f"Removed credential for '{name}'")
        self.refresh()

    # ---- Defaults ----
    def apply_defaults(self):
        m_val = self.model_var.get().strip()
        s_val = self.small_var.get().strip()
        if m_val:
            self.config["model"] = m_val
        elif "model" in self.config:
            del self.config["model"]
        if s_val:
            self.config["small_model"] = s_val
        elif "small_model" in self.config:
            del self.config["small_model"]
        self._set_dirty(True, "Defaults applied — click Save Changes to write to disk")
        self.refresh()


if __name__ == "__main__":
    App().mainloop()